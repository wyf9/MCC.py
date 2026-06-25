from __future__ import annotations

import asyncio
import json
from collections.abc import Callable
from typing import Any, cast

from mcc.runtime.websocket import CLOSED, CLOSING, CONNECTING, OPEN, CloseInfo, TransportClosed
from mcc.types.protocol import JsonValue

_CLOSE_MARKER = object()


class FakeTransport:
    def __init__(self) -> None:
        self.sent_frames: list[str] = []
        self.ready_state: int = CONNECTING
        self._queue: asyncio.Queue[Any] = asyncio.Queue()
        self._close_info: CloseInfo | None = None

    async def connect(self) -> None:
        self.ready_state = OPEN

    async def recv(self) -> str:
        item = await self._queue.get()
        if item is _CLOSE_MARKER:
            self.ready_state = CLOSED
            assert self._close_info is not None
            raise TransportClosed(self._close_info)
        return cast(str, item)

    async def send(self, frame: str) -> None:
        self.sent_frames.append(frame)

    def close(self, code: int | None = None, reason: str | None = None) -> None:
        if self.ready_state in (CLOSED, CLOSING):
            return
        self.ready_state = CLOSING
        self._close_info = CloseInfo(code if code is not None else 1000, reason or "", True)
        self._queue.put_nowait(_CLOSE_MARKER)
        self.ready_state = CLOSED

    def receive(self, frame: str) -> None:
        self._queue.put_nowait(frame)

    def server_close(
        self,
        code: int = 1000,
        reason: str = "server close",
        clean: bool = True,
    ) -> None:
        if self.ready_state == CLOSED:
            return
        self.ready_state = CLOSED
        self._close_info = CloseInfo(code, reason, clean)
        self._queue.put_nowait(_CLOSE_MARKER)


class FakeTransportFactoryHarness:
    def __init__(self) -> None:
        self.transports: list[FakeTransport] = []

    def factory(self, url: str) -> FakeTransport:
        transport = FakeTransport()
        self.transports.append(transport)
        return transport


def create_fake_transport_factory() -> FakeTransportFactoryHarness:
    return FakeTransportFactoryHarness()


def make_envelope(event: str, data: JsonValue | None) -> str:
    payload = "N/A" if data == "N/A" or data is None else json.dumps(data)
    return json.dumps({"event": event, "data": payload})


def parse_sent_frame(frame: str) -> dict[str, Any]:
    return json.loads(frame)


class ManualTimerApi:
    def __init__(self) -> None:
        self._pending: list[Callable[[], None] | None] = []

    def set_timeout(self, callback: Callable[[], None], delay_ms: float) -> int:
        self._pending.append(callback)
        return len(self._pending) - 1

    def clear_timeout(self, handle: Any) -> None:
        if handle is None:
            return
        if isinstance(handle, int) and 0 <= handle < len(self._pending):
            self._pending[handle] = None

    async def advance(self) -> None:
        callbacks = [cb for cb in self._pending if cb is not None]
        self._pending.clear()
        for callback in callbacks:
            callback()
            await asyncio.sleep(0)


async def flush() -> None:
    await asyncio.sleep(0)
    await asyncio.sleep(0)
