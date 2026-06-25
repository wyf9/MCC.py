from __future__ import annotations

from mcc.types.protocol import CloseInfo, OnWsCommandResponsePayload


class MccError(Exception):
    pass


class MccTransportUnavailableError(MccError):
    pass


class MccProtocolParseError(MccError):
    def __init__(self, message: str, frame: str, cause: BaseException | None = None) -> None:
        super().__init__(message)
        self.frame = frame
        if cause is not None:
            self.__cause__ = cause


class MccTimeoutError(MccError):
    def __init__(self, command_name: str, request_id: str) -> None:
        super().__init__(
            f"Timed out waiting for {command_name} response (requestId: {request_id}).",
        )
        self.command_name = command_name
        self.request_id = request_id


class MccTransportClosedError(MccError):
    def __init__(self, message: str, close_info: CloseInfo) -> None:
        super().__init__(message)
        self.close_info = close_info


class MccCommandError(MccError):
    def __init__(
        self,
        command_name: str,
        response: OnWsCommandResponsePayload,
        cause: BaseException | None = None,
    ) -> None:
        message = response.message or f"{command_name} failed without an error message."
        super().__init__(message)
        self.command_name = command_name
        self.response = response
        if cause is not None:
            self.__cause__ = cause


class MccAuthenticationError(MccCommandError):
    pass
