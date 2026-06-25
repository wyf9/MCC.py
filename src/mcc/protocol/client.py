from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal, TypedDict

from mcc.core.errors import MccTimeoutError, MccTransportClosedError
from mcc.core.event_emitter import TypedEventEmitter
from mcc.core.json import expect_json_object, expect_string, parse_json_text
from mcc.core.logger import MccLogger, noop_logger
from mcc.protocol.events import (
    is_known_protocol_event_name,
    parse_known_protocol_event,
)
from mcc.runtime.websocket import (
    CloseInfo,
    Transport,
    TransportClosed,
    WebSocketFactory,
    default_web_socket_factory,
)
from mcc.types.protocol import (
    JsonValue,
    OnWsCommandResponsePayload,
    RawProtocolEnvelope,
    RawProtocolEvent,
)

MccProtocolClientState = Literal["idle", "connecting", "connected", "closing"]


class _MccProtocolClientOptionsRequired(TypedDict):
    url: str


class MccProtocolClientOptions(_MccProtocolClientOptionsRequired, total=False):
    logger: MccLogger
    request_timeout_ms: float
    request_id_factory: Callable[[], str]
    web_socket_factory: WebSocketFactory


@dataclass(slots=True)
class _PendingRequest:
    command_name: str
    request_id: str
    future: asyncio.Future[OnWsCommandResponsePayload]


def _default_request_id_factory() -> str:
    return str(uuid.uuid4())


class MccProtocolClient:
    def __init__(self, options: MccProtocolClientOptions) -> None:
        self._url = options["url"]
        self._logger: MccLogger = options.get("logger", noop_logger)
        self._request_timeout_ms: float = options.get("request_timeout_ms", 5000.0)
        self._request_id_factory: Callable[[], str] = options.get(
            "request_id_factory",
            _default_request_id_factory,
        )
        self._web_socket_factory: WebSocketFactory = options.get(
            "web_socket_factory",
            default_web_socket_factory,
        )
        self._events = TypedEventEmitter()
        self._state: MccProtocolClientState = "idle"
        self._transport: Transport | None = None
        self._pending: dict[str, _PendingRequest] = {}
        self._open_lock = asyncio.Lock()
        self._reader_task: asyncio.Task[None] | None = None

    def get_state(self) -> MccProtocolClientState:
        return self._state

    def get_url(self) -> str:
        return self._url

    def is_connected(self) -> bool:
        return self._state == "connected"

    def get_request_timeout_ms(self) -> float:
        return self._request_timeout_ms

    def on(self, event_name: str, listener: Callable[..., None]) -> Callable[[], None]:
        return self._events.on(event_name, listener)

    def once(self, event_name: str, listener: Callable[..., None]) -> Callable[[], None]:
        return self._events.once(event_name, listener)

    def off(self, event_name: str, listener: Callable[..., None]) -> None:
        self._events.off(event_name, listener)

    async def wait_for(self, event_name: str, options: Any = None) -> Any:
        return await self._events.wait_for(event_name, options)

    async def open(self) -> None:
        async with self._open_lock:
            if self._state == "connected":
                return
            self._state = "connecting"
            transport = self._web_socket_factory(self._url)
            self._transport = transport
            try:
                await transport.connect()
            except Exception as error:
                self._state = "idle"
                self._transport = None
                self._logger.error("WebSocket connection failed.", error)
                self._events.emit("error", error)
                raise
            self._state = "connected"
            self._logger.info("WebSocket connection opened.")
            self._reader_task = asyncio.get_event_loop().create_task(self._reader_loop())
            self._events.emit("open")

    async def close(self, code: int | None = None, reason: str | None = None) -> None:
        if self._transport is None or self._state == "idle":
            return
        if self._state == "closing":
            if self._reader_task is not None:
                await asyncio.gather(self._reader_task, return_exceptions=True)
            return
        self._state = "closing"
        self._transport.close(code, reason)
        if self._reader_task is not None:
            await asyncio.gather(self._reader_task, return_exceptions=True)
        self._state = "idle"
        self._transport = None

    async def send_plain_text(self, text: str) -> None:
        self._assert_connected()
        await self._send_frame(text)

    async def send_command(
        self,
        command_name: str,
        parameters: list[JsonValue] | None = None,
        timeout_ms: float | None = None,
    ) -> OnWsCommandResponsePayload:
        self._assert_connected()
        request_id = self._request_id_factory()
        frame = json.dumps(
            {"command": command_name, "requestId": request_id, "parameters": parameters or []},
        )
        loop = asyncio.get_event_loop()
        future: asyncio.Future[OnWsCommandResponsePayload] = loop.create_future()
        self._pending[request_id] = _PendingRequest(
            command_name=command_name,
            request_id=request_id,
            future=future,
        )
        try:
            await self._send_frame(frame)
        except Exception as error:
            self._pending.pop(request_id, None)
            raise error
        timeout = (timeout_ms if timeout_ms is not None else self._request_timeout_ms) / 1000
        try:
            return await asyncio.wait_for(future, timeout)
        except TimeoutError:
            self._pending.pop(request_id, None)
            raise MccTimeoutError(command_name, request_id) from None

    async def _send_frame(self, frame: str) -> None:
        self._assert_connected()
        self._logger.debug("Sending WebSocket frame.", frame)
        self._events.emit("raw_frame_sent", frame)
        assert self._transport is not None
        await self._transport.send(frame)

    async def _reader_loop(self) -> None:
        assert self._transport is not None
        try:
            while True:
                frame = await self._transport.recv()
                self._handle_message(frame)
        except TransportClosed as error:
            self._handle_close(error.close_info)
        except Exception as error:
            self._logger.error("WebSocket reader loop failed.", error)
            self._events.emit("error", error)
            self._handle_close(CloseInfo(0, "reader error", False))

    def _handle_message(self, frame: str) -> None:
        self._events.emit("raw_frame_received", frame)
        self._logger.debug("Received WebSocket frame.", frame)
        try:
            envelope_value = parse_json_text(frame, "protocol envelope")
            envelope = expect_json_object(envelope_value, "protocol envelope")
            event_name = expect_string(
                envelope.get("event"),
                "protocol envelope.event",
                frame,
            )
            raw_data = expect_string(
                envelope.get("data"),
                "protocol envelope.data",
                frame,
            )
            self._events.emit(
                "raw_envelope",
                RawProtocolEnvelope(event=event_name, data=raw_data),
            )
            parsed_data = (
                None if raw_data == "N/A" else parse_json_text(raw_data, f"{event_name} payload")
            )
            raw_protocol_event = RawProtocolEvent(
                envelope=RawProtocolEnvelope(event=event_name, data=raw_data),
                event=event_name,
                raw_data=raw_data,
                data=parsed_data,
            )
            self._events.emit("raw_protocol_event", raw_protocol_event)
            if not is_known_protocol_event_name(event_name):
                self._events.emit("unknown_protocol_event", raw_protocol_event)
                return
            normalized = parse_known_protocol_event(event_name, parsed_data, raw_data)
            if event_name == "OnWsCommandResponse":
                self._resolve_pending(normalized)
            if normalized is None:
                self._events.emit(event_name)
            else:
                self._events.emit(event_name, normalized)
        except Exception as error:
            parse_error = (
                error
                if isinstance(error, Exception)
                else Exception(
                    "Unknown protocol frame parsing failure.",
                )
            )
            self._logger.error("Failed to process WebSocket frame.", parse_error)
            self._events.emit("parsing_error", parse_error)

    def _resolve_pending(self, response: OnWsCommandResponsePayload) -> None:
        pending = self._pending.pop(response.request_id, None)
        if pending is not None and not pending.future.done():
            pending.future.set_result(response)

    def _handle_close(self, close_info: CloseInfo) -> None:
        if self._state == "idle":
            return
        self._state = "idle"
        self._logger.info("WebSocket connection closed.", close_info)
        self._reject_all_pending(
            MccTransportClosedError(
                "WebSocket transport closed before a response arrived.",
                close_info,
            ),
        )
        self._events.emit("close", close_info)

    def _reject_all_pending(self, error: Exception) -> None:
        for pending in list(self._pending.values()):
            if not pending.future.done():
                pending.future.set_exception(error)
        self._pending.clear()

    def _assert_connected(self) -> None:
        if self._transport is None or self._state != "connected":
            raise MccTransportClosedError(
                "WebSocket transport is not connected.",
                CloseInfo(0, "not connected", False),
            )
