from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any, Protocol, cast, runtime_checkable

from mcc.types.protocol import CloseInfo as CloseInfo

CONNECTING = 0
OPEN = 1
CLOSING = 2
CLOSED = 3


class TransportClosed(Exception):
    def __init__(self, close_info: CloseInfo) -> None:
        super().__init__(
            f"WebSocket transport closed (code={close_info.code}, reason={close_info.reason!r}).",
        )
        self.close_info = close_info


@runtime_checkable
class Transport(Protocol):
    @property
    def ready_state(self) -> int: ...

    async def connect(self) -> None: ...

    async def recv(self) -> str: ...

    async def send(self, frame: str) -> None: ...

    def close(self, code: int | None = None, reason: str | None = None) -> None: ...


WebSocketFactory = Callable[[str], Transport]


@runtime_checkable
class TimerApi(Protocol):
    def set_timeout(self, callback: Callable[[], None], delay_ms: float) -> Any: ...

    def clear_timeout(self, handle: Any) -> None: ...


class AsyncioTimerApi:
    def set_timeout(self, callback: Callable[[], None], delay_ms: float) -> Any:
        loop = asyncio.get_event_loop()
        return loop.call_later(delay_ms / 1000, callback)

    def clear_timeout(self, handle: Any) -> None:
        if handle is not None:
            handle.cancel()


class DefaultTransport:
    def __init__(self, url: str) -> None:
        self._url = url
        self._conn: Any = None
        self.ready_state = CONNECTING
        self._close_task: asyncio.Task[None] | None = None
        self._ConnectionClosed: Any = None

    async def connect(self) -> None:
        import websockets
        from websockets.exceptions import ConnectionClosed

        self._conn = await websockets.connect(self._url)
        self.ready_state = OPEN
        self._ConnectionClosed = ConnectionClosed

    async def recv(self) -> str:
        try:
            data = await self._conn.recv()
        except self._ConnectionClosed as error:
            code = getattr(error, "code", None) or 0
            reason = getattr(error, "reason", None) or ""
            clean = not getattr(error, "rcvd_then_sent", False) and code is not None
            self.ready_state = CLOSED
            raise TransportClosed(CloseInfo(int(code), reason, clean)) from error
        if isinstance(data, bytes):
            return data.decode("utf-8")
        return cast(str, data)

    async def send(self, frame: str) -> None:
        await self._conn.send(frame)

    def close(self, code: int | None = None, reason: str | None = None) -> None:
        if self.ready_state in (CLOSED, CLOSING):
            return
        self.ready_state = CLOSING
        if self._conn is None:
            self.ready_state = CLOSED
            return

        async def _close() -> None:
            try:
                await self._conn.close(code, reason)
            finally:
                self.ready_state = CLOSED

        loop = asyncio.get_event_loop()
        self._close_task = loop.create_task(_close())


def default_web_socket_factory(url: str) -> Transport:
    return DefaultTransport(url)


def create_mcc_url(
    host: str = "127.0.0.1",
    port: int = 8043,
    secure: bool = False,
    path: str = "/",
) -> str:
    pathname = path if path.startswith("/") else f"/{path}"
    scheme = "wss" if secure else "ws"
    return f"{scheme}://{host}:{port}{pathname}"
