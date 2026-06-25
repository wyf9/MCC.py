from __future__ import annotations

import sys
from typing import Protocol, runtime_checkable


@runtime_checkable
class MccLogger(Protocol):
    def debug(self, message: str, context: object = None) -> None: ...
    def info(self, message: str, context: object = None) -> None: ...
    def warn(self, message: str, context: object = None) -> None: ...
    def error(self, message: str, context: object = None) -> None: ...


class NoopLogger:
    def debug(self, message: str, context: object = None) -> None:
        pass

    def info(self, message: str, context: object = None) -> None:
        pass

    def warn(self, message: str, context: object = None) -> None:
        pass

    def error(self, message: str, context: object = None) -> None:
        pass


class ConsoleLogger:
    def info(self, message: str, context: object = None) -> None:
        self._log("Info", message, context)

    def warn(self, message: str, context: object = None) -> None:
        self._log("Warn", message, context)

    def error(self, message: str, context: object = None) -> None:
        self._log("Error", message, context)

    def debug(self, message: str, context: object = None) -> None:
        self._log("Debug", message, context)

    def _log(self, level: str, message: str, context: object = None) -> None:
        line = f"[MCC.py][{level}] {message}"
        if context is not None:
            line = f"{line} {context!r}"
        print(line, file=sys.stderr)


noop_logger: MccLogger = NoopLogger()
