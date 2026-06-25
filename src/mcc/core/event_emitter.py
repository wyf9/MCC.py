from __future__ import annotations

import asyncio
import inspect
from collections.abc import Callable
from typing import Any, TypedDict


class WaitForOptions(TypedDict, total=False):
    predicate: Callable[..., bool]
    timeout_ms: float


class TypedEventEmitter:
    def __init__(self) -> None:
        self._listeners: dict[str, set[Callable[..., None]]] = {}
        self._background_tasks: set[asyncio.Task[Any]] = set()

    def on(self, event_name: str, listener: Callable[..., None]) -> Callable[[], None]:
        listeners = self._listeners.setdefault(event_name, set())
        listeners.add(listener)

        def unsubscribe() -> None:
            self.off(event_name, listener)

        return unsubscribe

    def once(self, event_name: str, listener: Callable[..., None]) -> Callable[[], None]:
        def once_listener(*args: Any) -> None:
            off()
            listener(*args)

        off = self.on(event_name, once_listener)
        return off

    def off(self, event_name: str, listener: Callable[..., None]) -> None:
        listeners = self._listeners.get(event_name)
        if not listeners:
            return
        listeners.discard(listener)
        if not listeners:
            self._listeners.pop(event_name, None)

    def emit(self, event_name: str, *args: Any) -> None:
        listeners = self._listeners.get(event_name)
        if not listeners:
            return
        for listener in list(listeners):
            result = listener(*args)
            if inspect.isawaitable(result):
                loop = asyncio.get_event_loop()
                task = loop.create_task(result)
                self._background_tasks.add(task)
                task.add_done_callback(self._background_tasks.discard)

    def emit_dynamic(self, event_name: str, args: list[Any]) -> None:
        self.emit(event_name, *args)

    async def wait_for(
        self,
        event_name: str,
        options: WaitForOptions | None = None,
    ) -> Any:
        predicate = options.get("predicate") if options else None
        timeout_ms = options.get("timeout_ms") if options else None

        loop = asyncio.get_event_loop()
        future: asyncio.Future[Any] = loop.create_future()
        unsubscribe: Callable[[], None] | None = None

        def on_event(*args: Any) -> None:
            if predicate is not None and not predicate(*args):
                return
            if unsubscribe is not None:
                unsubscribe()
            if not future.done():
                future.set_result(args[0] if args else None)

        unsubscribe = self.on(event_name, on_event)

        try:
            if timeout_ms is not None:
                return await asyncio.wait_for(future, timeout_ms / 1000)
            return await future
        except TimeoutError:
            if unsubscribe is not None:
                unsubscribe()
            raise
