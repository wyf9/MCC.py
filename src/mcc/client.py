from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any, TypedDict, cast

from mcc.core.errors import MccAuthenticationError, MccCommandError
from mcc.core.event_emitter import TypedEventEmitter, WaitForOptions
from mcc.core.logger import MccLogger, noop_logger
from mcc.protocol.client import MccProtocolClient, MccProtocolClientOptions
from mcc.protocol.commands import ProtocolCommandDefinition, command_definitions
from mcc.protocol.events import KNOWN_PROTOCOL_EVENT_NAMES
from mcc.runtime.websocket import (
    AsyncioTimerApi,
    CloseInfo,
    TimerApi,
    WebSocketFactory,
)
from mcc.types.protocol import (
    CommandBlockFlagsInput,
    CommandBlockModeInput,
    DirectionInput,
    Entity,
    EntityActionTypeInput,
    HandInput,
    InteractTypeInput,
    JsonObject,
    JsonValue,
    Location,
    OnMccCommandResponsePayload,
    OnWsCommandResponsePayload,
    WindowActionTypeInput,
)


class MccReconnectOptions(TypedDict, total=False):
    attempts: int
    delay_ms: float


class _MccClientOptionsRequired(TypedDict):
    url: str


class MccClientOptions(_MccClientOptionsRequired, total=False):
    logger: MccLogger
    password: str
    reconnect: bool | MccReconnectOptions
    session_id: str
    request_timeout_ms: float
    request_id_factory: Callable[[], str]
    timer_api: TimerApi
    web_socket_factory: WebSocketFactory


class _ReconnectScheduledDetails(TypedDict):
    attempt: int
    delay_ms: float


class _ReconnectExhaustedDetails(TypedDict):
    attempts: int
    close_info: CloseInfo


_FORWARDED_PROTOCOL_EVENT_NAMES: tuple[str, ...] = (
    "open",
    "close",
    "error",
    "raw_frame_sent",
    "raw_frame_received",
    "raw_envelope",
    "raw_protocol_event",
    "unknown_protocol_event",
    "parsing_error",
    *KNOWN_PROTOCOL_EVENT_NAMES,
)


class _PendingMccCommand:
    def __init__(
        self,
        command: str,
        resolve: Callable[[OnMccCommandResponsePayload], None],
        reject: Callable[[BaseException], None],
    ) -> None:
        self.command = command
        self.resolve = resolve
        self.reject = reject


class MccClient:
    def __init__(self, options: MccClientOptions) -> None:
        self._url = options["url"]
        self._logger: MccLogger = options.get("logger", noop_logger)
        self._request_timeout_ms: float = options.get("request_timeout_ms", 5000.0)
        self._password: str | None = options.get("password")
        self._session_id: str | None = options.get("session_id")
        self._reconnect: bool | MccReconnectOptions = options.get("reconnect", False)
        self._timer_api: TimerApi = options.get("timer_api", AsyncioTimerApi())
        self._events = TypedEventEmitter()
        protocol_options: dict[str, Any] = {
            "url": self._url,
            "logger": self._logger,
            "request_timeout_ms": self._request_timeout_ms,
        }
        request_id_factory = options.get("request_id_factory")
        if request_id_factory is not None:
            protocol_options["request_id_factory"] = request_id_factory
        web_socket_factory = options.get("web_socket_factory")
        if web_socket_factory is not None:
            protocol_options["web_socket_factory"] = web_socket_factory
        self._protocol_client = MccProtocolClient(
            cast(MccProtocolClientOptions, protocol_options),
        )

        for event_name in _FORWARDED_PROTOCOL_EVENT_NAMES:
            self._protocol_client.on(
                event_name,
                lambda *args, name=event_name: self._events.emit_dynamic(name, list(args)),
            )

        self._protocol_client.on("close", lambda close_info: self._handle_close(close_info))

        self._connect_lock = asyncio.Lock()
        self._manual_disconnect = False
        self._suppress_reconnect = False
        self._reconnect_attempt = 0
        self._reconnect_timer: Any = None
        self._pending_mcc_commands: list[_PendingMccCommand] = []
        self._running_mcc_command_queue = False

    @property
    def protocol_client(self) -> MccProtocolClient:
        return self._protocol_client

    def get_state(self) -> Any:
        return self._protocol_client.get_state()

    def get_url(self) -> str:
        return self._url

    def is_connected(self) -> bool:
        return self._protocol_client.is_connected()

    def on(self, event_name: str, listener: Callable[..., None]) -> Callable[[], None]:
        return self._events.on(event_name, listener)

    def once(self, event_name: str, listener: Callable[..., None]) -> Callable[[], None]:
        return self._events.once(event_name, listener)

    def off(self, event_name: str, listener: Callable[..., None]) -> None:
        self._events.off(event_name, listener)

    async def wait_for(self, event_name: str, options: WaitForOptions | None = None) -> Any:
        return await self._events.wait_for(event_name, options)

    async def connect(self) -> None:
        async with self._connect_lock:
            if self._protocol_client.is_connected():
                return
            self._manual_disconnect = False
            self._clear_reconnect_timer()
            await self._protocol_client.open()
            try:
                if self._password is not None:
                    await self.authenticate(self._password)
                if self._session_id is not None:
                    await self.change_session_id(self._session_id)
            except Exception as error:
                if isinstance(error, MccAuthenticationError):
                    self._suppress_reconnect = True
                await self._protocol_client.close()
                raise
            self._reconnect_attempt = 0
            self._events.emit("ready")

    async def disconnect(self, code: int | None = None, reason: str | None = None) -> None:
        self._manual_disconnect = True
        self._clear_reconnect_timer()
        await self._protocol_client.close(code, reason)

    async def authenticate(self, password: str) -> None:
        await self._execute(command_definitions["Authenticate"], password)
        self._password = password
        self._events.emit("authenticated")

    async def change_session_id(self, session_id: str) -> None:
        await self._execute(command_definitions["ChangeSessionId"], session_id)
        self._session_id = session_id
        self._events.emit("session_changed", session_id)

    async def send_chat(self, message: str) -> None:
        await self._protocol_client.send_plain_text(message)

    async def send_mcc_command(self, command: str) -> OnMccCommandResponsePayload:
        normalized = command if command.startswith("/") else f"/{command}"
        loop = asyncio.get_event_loop()
        future: asyncio.Future[OnMccCommandResponsePayload] = loop.create_future()
        self._pending_mcc_commands.append(
            _PendingMccCommand(
                command=normalized,
                resolve=future.set_result,
                reject=future.set_exception,
            ),
        )
        if not self._running_mcc_command_queue:
            self._running_mcc_command_queue = True
            asyncio.get_event_loop().create_task(self._drain_mcc_command_queue())
        return await future

    async def log_to_console(self, message: str) -> None:
        await self._execute(command_definitions["LogToConsole"], message)

    async def log_debug_to_console(self, message: str) -> None:
        await self._execute(command_definitions["LogDebugToConsole"], message)

    async def log_to_console_translated(self, message: str) -> None:
        await self._execute(command_definitions["LogToConsoleTranslated"], message)

    async def log_debug_to_console_translated(self, message: str) -> None:
        await self._execute(command_definitions["LogDebugToConsoleTranslated"], message)

    async def reconnect_to_server(self, extra_attempts: int = 3, delay_seconds: int = 0) -> None:
        await self._execute(
            command_definitions["ReconnectToTheServer"],
            extra_attempts,
            delay_seconds,
        )

    async def disconnect_and_exit(self) -> None:
        await self._execute(command_definitions["DisconnectAndExit"])

    async def send_private_message(self, player_name: str, message: str) -> None:
        await self._execute(command_definitions["SendPrivateMessage"], player_name, message)

    async def run_script(self, file_name: str) -> None:
        await self._execute(command_definitions["RunScript"], file_name)

    async def get_terrain_enabled(self) -> bool:
        return cast(bool, await self._execute(command_definitions["GetTerrainEnabled"]))

    async def set_terrain_enabled(self, enabled: bool) -> None:
        await self._execute(command_definitions["SetTerrainEnabled"], enabled)

    async def get_entity_handling_enabled(self) -> bool:
        return cast(bool, await self._execute(command_definitions["GetEntityHandlingEnabled"]))

    async def sneak(self, enabled: bool) -> None:
        await self._execute(command_definitions["Sneak"], enabled)

    async def send_entity_action(self, action_type: EntityActionTypeInput) -> None:
        await self._execute(command_definitions["SendEntityAction"], action_type)

    async def dig_block(self, location: Location, direction: DirectionInput = "Down") -> None:
        await self._execute(command_definitions["DigBlock"], location, direction)

    async def set_slot(self, slot: int) -> None:
        await self._execute(command_definitions["SetSlot"], slot)

    async def get_world(self) -> JsonObject:
        return cast(JsonObject, await self._execute(command_definitions["GetWorld"]))

    async def get_entities(self) -> dict[str, Entity]:
        return cast(dict[str, Entity], await self._execute(command_definitions["GetEntities"]))

    async def get_players_latency(self) -> JsonValue:
        return cast(JsonValue, await self._execute(command_definitions["GetPlayersLatency"]))

    async def get_current_location(self) -> Location:
        return cast(Location, await self._execute(command_definitions["GetCurrentLocation"]))

    async def move_to_location(
        self,
        location: Location,
        options: MoveToLocationOptions | None = None,
    ) -> None:
        opts = options or {}
        await self._execute(
            command_definitions["MoveToLocation"],
            location,
            opts.get("allow_unsafe", False),
            opts.get("allow_direct_teleport", False),
            opts.get("max_offset", 0),
            opts.get("min_offset", 0),
        )

    async def client_is_moving(self) -> bool:
        return cast(bool, await self._execute(command_definitions["ClientIsMoving"]))

    async def look_at_location(self, location: Location) -> None:
        await self._execute(command_definitions["LookAtLocation"], location)

    async def get_timestamp(self) -> str:
        return cast(str, await self._execute(command_definitions["GetTimestamp"]))

    async def get_server_port(self) -> int | float:
        return cast(int | float, await self._execute(command_definitions["GetServerPort"]))

    async def get_server_host(self) -> str:
        return cast(str, await self._execute(command_definitions["GetServerHost"]))

    async def get_username(self) -> str:
        return cast(str, await self._execute(command_definitions["GetUsername"]))

    async def get_gamemode(self) -> int | float:
        return cast(int | float, await self._execute(command_definitions["GetGamemode"]))

    async def get_yaw(self) -> int | float:
        return cast(int | float, await self._execute(command_definitions["GetYaw"]))

    async def get_pitch(self) -> int | float:
        return cast(int | float, await self._execute(command_definitions["GetPitch"]))

    async def get_user_uuid(self) -> str:
        return cast(str, await self._execute(command_definitions["GetUserUUID"]))

    async def get_online_players(self) -> list[str]:
        return cast(list[str], await self._execute(command_definitions["GetOnlinePlayers"]))

    async def get_online_players_with_uuid(self) -> dict[str, str]:
        return cast(
            dict[str, str],
            await self._execute(command_definitions["GetOnlinePlayersWithUUID"]),
        )

    async def get_server_tps(self) -> int | float:
        return cast(int | float, await self._execute(command_definitions["GetServerTPS"]))

    async def interact_entity(
        self,
        entity_id: int,
        interact_type: InteractTypeInput,
        hand: HandInput = "MainHand",
    ) -> None:
        await self._execute(
            command_definitions["InteractEntity"],
            entity_id,
            interact_type,
            hand,
        )

    async def creative_give(self, slot: int, item_type: str | int, count: int) -> None:
        await self._execute(command_definitions["CreativeGive"], slot, item_type, count)

    async def creative_delete(self, slot: int) -> None:
        await self._execute(command_definitions["CreativeDelete"], slot)

    async def send_animation(self, hand: HandInput = "MainHand") -> None:
        await self._execute(command_definitions["SendAnimation"], hand)

    async def send_place_block(
        self,
        location: Location,
        direction: DirectionInput,
        hand: HandInput = "MainHand",
    ) -> None:
        await self._execute(
            command_definitions["SendPlaceBlock"],
            location,
            direction,
            hand,
        )

    async def use_item_in_hand(self) -> None:
        await self._execute(command_definitions["UseItemInHand"])

    async def get_inventory_enabled(self) -> bool:
        return cast(bool, await self._execute(command_definitions["GetInventoryEnabled"]))

    async def get_player_inventory(self) -> JsonObject:
        return cast(JsonObject, await self._execute(command_definitions["GetPlayerInventory"]))

    async def get_inventories(self) -> JsonValue:
        return cast(JsonValue, await self._execute(command_definitions["GetInventories"]))

    async def window_action(
        self,
        inventory_id: int,
        slot: int,
        action_type: WindowActionTypeInput,
    ) -> None:
        await self._execute(command_definitions["WindowAction"], inventory_id, slot, action_type)

    async def change_slot(self, slot: int) -> None:
        await self._execute(command_definitions["ChangeSlot"], slot)

    async def get_current_slot(self) -> int | float:
        return cast(int | float, await self._execute(command_definitions["GetCurrentSlot"]))

    async def clear_inventories(self) -> None:
        await self._execute(command_definitions["ClearInventories"])

    async def update_sign(
        self,
        location: Location,
        line1: str,
        line2: str,
        line3: str,
        line4: str,
    ) -> None:
        await self._execute(
            command_definitions["UpdateSign"],
            location,
            line1,
            line2,
            line3,
            line4,
        )

    async def select_trade(self, trade_index: int) -> None:
        await self._execute(command_definitions["SelectTrade"], trade_index)

    async def update_command_block(
        self,
        location: Location,
        command: str,
        mode: CommandBlockModeInput,
        flags: CommandBlockFlagsInput,
    ) -> None:
        await self._execute(
            command_definitions["UpdateCommandBlock"],
            location,
            command,
            mode,
            flags,
        )

    async def close_inventory(self, inventory_id: int) -> None:
        await self._execute(command_definitions["CloseInventory"], inventory_id)

    async def get_max_chat_message_length(self) -> int | float:
        return cast(
            int | float, await self._execute(command_definitions["GetMaxChatMessageLength"])
        )

    async def respawn(self) -> None:
        await self._execute(command_definitions["Respawn"])

    async def get_protocol_version(self) -> int | float:
        return cast(int | float, await self._execute(command_definitions["GetProtocolVersion"]))

    async def get_item_type_mappings(self) -> dict[str, int | float]:
        return cast(
            dict[str, int | float],
            await self._execute(command_definitions["GetItemTypeMappings"]),
        )

    async def get_entity_type_mappings(self) -> dict[str, int | float]:
        return cast(
            dict[str, int | float],
            await self._execute(command_definitions["GetEntityTypeMappings"]),
        )

    async def _execute(self, definition: ProtocolCommandDefinition, *args: Any) -> Any:
        response = await self._protocol_client.send_command(
            definition.name,
            definition.encode(*args),
            self._request_timeout_ms,
        )
        if not response.success:
            raise _create_command_error(definition.name, response)
        return definition.parse(response)

    def _handle_close(self, close_info: CloseInfo) -> None:
        if self._manual_disconnect:
            return
        if self._suppress_reconnect:
            self._suppress_reconnect = False
            return
        reconnect_options = _normalize_reconnect_options(self._reconnect)
        if reconnect_options is None:
            return
        attempts, delay_ms = reconnect_options
        if self._reconnect_attempt >= attempts:
            self._events.emit(
                "reconnect_exhausted",
                _ReconnectExhaustedDetails(attempts=attempts, close_info=close_info),
            )
            return
        self._reconnect_attempt += 1
        self._events.emit(
            "reconnect_scheduled",
            _ReconnectScheduledDetails(attempt=self._reconnect_attempt, delay_ms=delay_ms),
        )

        def schedule_reconnect() -> None:
            asyncio.get_event_loop().create_task(self._safe_reconnect())

        self._reconnect_timer = self._timer_api.set_timeout(schedule_reconnect, delay_ms)

    async def _safe_reconnect(self) -> None:
        try:
            await self.connect()
        except Exception as error:
            self._logger.warn("Reconnect attempt failed.", error)

    def _clear_reconnect_timer(self) -> None:
        if self._reconnect_timer is None:
            return
        self._timer_api.clear_timeout(self._reconnect_timer)
        self._reconnect_timer = None

    async def _drain_mcc_command_queue(self) -> None:
        try:
            while self._pending_mcc_commands:
                next_command = self._pending_mcc_commands[0]
                try:
                    wait_promise = self._protocol_client.wait_for(
                        "OnMccCommandResponse",
                        {"timeout_ms": self._request_timeout_ms},
                    )
                    await self._protocol_client.send_plain_text(next_command.command)
                    response = await wait_promise
                    next_command.resolve(response)
                except BaseException as error:
                    next_command.reject(error)
                finally:
                    self._pending_mcc_commands.pop(0)
        finally:
            self._running_mcc_command_queue = False


class MoveToLocationOptions(TypedDict, total=False):
    allow_unsafe: bool
    allow_direct_teleport: bool
    max_offset: int | float
    min_offset: int | float


def _create_command_error(
    command_name: str,
    response: OnWsCommandResponsePayload,
) -> MccCommandError:
    if command_name == "Authenticate":
        return MccAuthenticationError(command_name, response)
    return MccCommandError(command_name, response)


def _normalize_reconnect_options(
    reconnect: bool | MccReconnectOptions,
) -> tuple[int, float] | None:
    if not reconnect:
        return None
    if reconnect is True:
        return (10, 30000.0)
    return (
        reconnect.get("attempts", 10),
        reconnect.get("delay_ms", 30000.0),
    )
