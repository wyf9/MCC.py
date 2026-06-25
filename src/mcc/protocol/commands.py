from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from mcc.core.json import (
    expect_boolean,
    expect_json_object,
    expect_number,
    expect_string,
    parse_json_text,
)
from mcc.types.protocol import (
    Direction,
    Hand,
    JsonObject,
    JsonValue,
    OnWsCommandResponsePayload,
)


@dataclass(frozen=True, slots=True)
class ProtocolCommandDefinition:
    name: str
    encode: Callable[..., list[JsonValue]]
    parse: Callable[[OnWsCommandResponsePayload], Any]


def define_command(
    name: str,
    encode: Callable[..., list[JsonValue]],
    parse: Callable[[OnWsCommandResponsePayload], Any],
) -> ProtocolCommandDefinition:
    return ProtocolCommandDefinition(name=name, encode=encode, parse=parse)


def _parse_void(response: OnWsCommandResponsePayload) -> None:
    return None


def _parse_json_message(response: OnWsCommandResponsePayload, command_name: str) -> JsonValue:
    return parse_json_text(
        expect_string(
            response.message,
            f"{command_name} response.message",
            _stringify(response),
        ),
        f"{command_name} response.message",
    )


def _parse_json_object_message(
    response: OnWsCommandResponsePayload,
    command_name: str,
) -> JsonObject:
    return expect_json_object(
        _parse_json_message(response, command_name), f"{command_name} response"
    )


def _parse_boolean_field(
    command_name: str, field_name: str
) -> Callable[[OnWsCommandResponsePayload], bool]:
    def parse(response: OnWsCommandResponsePayload) -> bool:
        payload = _parse_json_object_message(response, command_name)
        return expect_boolean(
            payload.get(field_name), f"{command_name}.{field_name}", _stringify(payload)
        )

    return parse


def _parse_number_field(
    command_name: str, field_name: str
) -> Callable[[OnWsCommandResponsePayload], int | float]:
    def parse(response: OnWsCommandResponsePayload) -> int | float:
        payload = _parse_json_object_message(response, command_name)
        return expect_number(
            payload.get(field_name), f"{command_name}.{field_name}", _stringify(payload)
        )

    return parse


def _parse_string_field(
    command_name: str, field_name: str
) -> Callable[[OnWsCommandResponsePayload], str]:
    def parse(response: OnWsCommandResponsePayload) -> str:
        payload = _parse_json_object_message(response, command_name)
        return expect_string(
            payload.get(field_name), f"{command_name}.{field_name}", _stringify(payload)
        )

    return parse


def _parse_json_value(command_name: str) -> Callable[[OnWsCommandResponsePayload], JsonValue]:
    def parse(response: OnWsCommandResponsePayload) -> JsonValue:
        return _parse_json_message(response, command_name)

    return parse


def _parse_json_object(command_name: str) -> Callable[[OnWsCommandResponsePayload], JsonObject]:
    def parse(response: OnWsCommandResponsePayload) -> JsonObject:
        return _parse_json_object_message(response, command_name)

    return parse


def _parse_record_of_numbers(
    command_name: str,
) -> Callable[[OnWsCommandResponsePayload], dict[str, int | float]]:
    def parse(response: OnWsCommandResponsePayload) -> dict[str, int | float]:
        payload = _parse_json_object_message(response, command_name)
        result: dict[str, int | float] = {}
        for key, value in payload.items():
            result[key] = expect_number(value, f"{command_name}.{key}", _stringify(payload))
        return result

    return parse


def _parse_record_of_strings(
    command_name: str,
) -> Callable[[OnWsCommandResponsePayload], dict[str, str]]:
    def parse(response: OnWsCommandResponsePayload) -> dict[str, str]:
        payload = _parse_json_object_message(response, command_name)
        result: dict[str, str] = {}
        for key, value in payload.items():
            result[key] = expect_string(value, f"{command_name}.{key}", _stringify(payload))
        return result

    return parse


def _parse_string_array(command_name: str) -> Callable[[OnWsCommandResponsePayload], list[str]]:
    def parse(response: OnWsCommandResponsePayload) -> list[str]:
        payload = _parse_json_message(response, command_name)
        if not isinstance(payload, list):
            raise ValueError(f"{command_name} response is not an array.")
        return [expect_string(value, f"{command_name}[]", _stringify(payload)) for value in payload]

    return parse


def _stringify(value: object) -> str:
    import json

    return json.dumps(value, default=str)


command_definitions: dict[str, ProtocolCommandDefinition] = {
    "Authenticate": define_command(
        "Authenticate",
        lambda password: [password],
        _parse_void,
    ),
    "ChangeSessionId": define_command(
        "ChangeSessionId",
        lambda session_id: [session_id],
        _parse_void,
    ),
    "LogToConsole": define_command(
        "LogToConsole",
        lambda message: [message],
        _parse_void,
    ),
    "LogDebugToConsole": define_command(
        "LogDebugToConsole",
        lambda message: [message],
        _parse_void,
    ),
    "LogToConsoleTranslated": define_command(
        "LogToConsoleTranslated",
        lambda message: [message],
        _parse_void,
    ),
    "LogDebugToConsoleTranslated": define_command(
        "LogDebugToConsoleTranslated",
        lambda message: [message],
        _parse_void,
    ),
    "ReconnectToTheServer": define_command(
        "ReconnectToTheServer",
        lambda extra_attempts=3, delay_seconds=0: [extra_attempts, delay_seconds],
        _parse_void,
    ),
    "DisconnectAndExit": define_command(
        "DisconnectAndExit",
        lambda: [],
        _parse_void,
    ),
    "SendPrivateMessage": define_command(
        "SendPrivateMessage",
        lambda player_name, message: [player_name, message],
        _parse_void,
    ),
    "RunScript": define_command(
        "RunScript",
        lambda file_name: [file_name],
        _parse_void,
    ),
    "GetTerrainEnabled": define_command(
        "GetTerrainEnabled",
        lambda: [],
        _parse_boolean_field("GetTerrainEnabled", "enabled"),
    ),
    "SetTerrainEnabled": define_command(
        "SetTerrainEnabled",
        lambda enabled: [enabled],
        _parse_void,
    ),
    "GetEntityHandlingEnabled": define_command(
        "GetEntityHandlingEnabled",
        lambda: [],
        _parse_boolean_field("GetEntityHandlingEnabled", "enabled"),
    ),
    "Sneak": define_command(
        "Sneak",
        lambda enabled: [enabled],
        _parse_void,
    ),
    "SendEntityAction": define_command(
        "SendEntityAction",
        lambda action_type: [action_type],
        _parse_void,
    ),
    "DigBlock": define_command(
        "DigBlock",
        lambda location, direction=Direction.DOWN: [
            location["x"],
            location["y"],
            location["z"],
            direction,
        ],
        _parse_void,
    ),
    "SetSlot": define_command(
        "SetSlot",
        lambda slot: [slot],
        _parse_void,
    ),
    "GetWorld": define_command(
        "GetWorld",
        lambda: [],
        _parse_json_object("GetWorld"),
    ),
    "GetEntities": define_command(
        "GetEntities",
        lambda: [],
        _parse_json_object("GetEntities"),
    ),
    "GetPlayersLatency": define_command(
        "GetPlayersLatency",
        lambda: [],
        _parse_json_value("GetPlayersLatency"),
    ),
    "GetCurrentLocation": define_command(
        "GetCurrentLocation",
        lambda: [],
        _parse_json_object("GetCurrentLocation"),
    ),
    "MoveToLocation": define_command(
        "MoveToLocation",
        lambda location, allow_unsafe=False, allow_direct_teleport=False, max_offset=0, min_offset=0: [
            location["x"],
            location["y"],
            location["z"],
            allow_unsafe,
            allow_direct_teleport,
            max_offset,
            min_offset,
        ],
        _parse_void,
    ),
    "ClientIsMoving": define_command(
        "ClientIsMoving",
        lambda: [],
        _parse_boolean_field("ClientIsMoving", "moving"),
    ),
    "LookAtLocation": define_command(
        "LookAtLocation",
        lambda location: [location["x"], location["y"], location["z"]],
        _parse_void,
    ),
    "GetTimestamp": define_command(
        "GetTimestamp",
        lambda: [],
        _parse_string_field("GetTimestamp", "timestamp"),
    ),
    "GetServerPort": define_command(
        "GetServerPort",
        lambda: [],
        _parse_number_field("GetServerPort", "port"),
    ),
    "GetServerHost": define_command(
        "GetServerHost",
        lambda: [],
        _parse_string_field("GetServerHost", "host"),
    ),
    "GetUsername": define_command(
        "GetUsername",
        lambda: [],
        _parse_string_field("GetUsername", "username"),
    ),
    "GetGamemode": define_command(
        "GetGamemode",
        lambda: [],
        _parse_number_field("GetGamemode", "gamemode"),
    ),
    "GetYaw": define_command(
        "GetYaw",
        lambda: [],
        _parse_number_field("GetYaw", "yaw"),
    ),
    "GetPitch": define_command(
        "GetPitch",
        lambda: [],
        _parse_number_field("GetPitch", "pitch"),
    ),
    "GetUserUUID": define_command(
        "GetUserUUID",
        lambda: [],
        _parse_string_field("GetUserUUID", "uuid"),
    ),
    "GetOnlinePlayers": define_command(
        "GetOnlinePlayers",
        lambda: [],
        _parse_string_array("GetOnlinePlayers"),
    ),
    "GetOnlinePlayersWithUUID": define_command(
        "GetOnlinePlayersWithUUID",
        lambda: [],
        _parse_record_of_strings("GetOnlinePlayersWithUUID"),
    ),
    "GetServerTPS": define_command(
        "GetServerTPS",
        lambda: [],
        _parse_number_field("GetServerTPS", "tps"),
    ),
    "InteractEntity": define_command(
        "InteractEntity",
        lambda entity_id, interact_type, hand=Hand.MAIN_HAND: [entity_id, interact_type, hand],
        _parse_void,
    ),
    "CreativeGive": define_command(
        "CreativeGive",
        lambda slot, item_type, count: [slot, item_type, count],
        _parse_void,
    ),
    "CreativeDelete": define_command(
        "CreativeDelete",
        lambda slot: [slot],
        _parse_void,
    ),
    "SendAnimation": define_command(
        "SendAnimation",
        lambda hand=Hand.MAIN_HAND: [hand],
        _parse_void,
    ),
    "SendPlaceBlock": define_command(
        "SendPlaceBlock",
        lambda location, direction, hand=Hand.MAIN_HAND: [
            location["x"],
            location["y"],
            location["z"],
            direction,
            hand,
        ],
        _parse_void,
    ),
    "UseItemInHand": define_command(
        "UseItemInHand",
        lambda: [],
        _parse_void,
    ),
    "GetInventoryEnabled": define_command(
        "GetInventoryEnabled",
        lambda: [],
        _parse_boolean_field("GetInventoryEnabled", "enabled"),
    ),
    "GetPlayerInventory": define_command(
        "GetPlayerInventory",
        lambda: [],
        _parse_json_object("GetPlayerInventory"),
    ),
    "GetInventories": define_command(
        "GetInventories",
        lambda: [],
        _parse_json_value("GetInventories"),
    ),
    "WindowAction": define_command(
        "WindowAction",
        lambda inventory_id, slot, action_type: [inventory_id, slot, action_type],
        _parse_void,
    ),
    "ChangeSlot": define_command(
        "ChangeSlot",
        lambda slot: [slot],
        _parse_void,
    ),
    "GetCurrentSlot": define_command(
        "GetCurrentSlot",
        lambda: [],
        _parse_number_field("GetCurrentSlot", "slot"),
    ),
    "ClearInventories": define_command(
        "ClearInventories",
        lambda: [],
        _parse_void,
    ),
    "UpdateSign": define_command(
        "UpdateSign",
        lambda location, line1, line2, line3, line4: [
            location["x"],
            location["y"],
            location["z"],
            line1,
            line2,
            line3,
            line4,
        ],
        _parse_void,
    ),
    "SelectTrade": define_command(
        "SelectTrade",
        lambda trade_index: [trade_index],
        _parse_void,
    ),
    "UpdateCommandBlock": define_command(
        "UpdateCommandBlock",
        lambda location, command, mode, flags: [
            location["x"],
            location["y"],
            location["z"],
            command,
            mode,
            flags,
        ],
        _parse_void,
    ),
    "CloseInventory": define_command(
        "CloseInventory",
        lambda inventory_id: [inventory_id],
        _parse_void,
    ),
    "GetMaxChatMessageLength": define_command(
        "GetMaxChatMessageLength",
        lambda: [],
        _parse_number_field("GetMaxChatMessageLength", "length"),
    ),
    "Respawn": define_command(
        "Respawn",
        lambda: [],
        _parse_void,
    ),
    "GetProtocolVersion": define_command(
        "GetProtocolVersion",
        lambda: [],
        _parse_number_field("GetProtocolVersion", "protocolVersion"),
    ),
    "GetItemTypeMappings": define_command(
        "GetItemTypeMappings",
        lambda: [],
        _parse_record_of_numbers("GetItemTypeMappings"),
    ),
    "GetEntityTypeMappings": define_command(
        "GetEntityTypeMappings",
        lambda: [],
        _parse_record_of_numbers("GetEntityTypeMappings"),
    ),
}

MccCommandName = str
