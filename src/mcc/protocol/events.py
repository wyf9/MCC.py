from __future__ import annotations

from typing import Any, Literal

from mcc.core.json import expect_boolean, expect_json_object, expect_string
from mcc.types.protocol import (
    MccEventName,
    OnMccCommandResponsePayload,
    OnWsCommandResponsePayload,
)

KNOWN_PROTOCOL_EVENT_NAMES: tuple[str, ...] = (
    "OnGameJoined",
    "OnWsConnectionClose",
    "OnWsCommandResponse",
    "OnMccCommandResponse",
    "OnChatPrivate",
    "OnChatPublic",
    "OnTeleportRequest",
    "OnChatRaw",
    "OnDisconnect",
    "OnBlockBreakAnimation",
    "OnEntityAnimation",
    "OnPlayerProperty",
    "OnServerTpsUpdate",
    "OnTimeUpdate",
    "OnEntityMove",
    "OnInternalCommand",
    "OnEntitySpawn",
    "OnEntityDespawn",
    "OnHeldItemChange",
    "OnHealthUpdate",
    "OnExplosion",
    "OnSetExperience",
    "OnGamemodeUpdate",
    "OnLatencyUpdate",
    "OnMapData",
    "OnTradeList",
    "OnTitle",
    "OnEntityEquipment",
    "OnEntityEffect",
    "OnScoreboardObjective",
    "OnUpdateScore",
    "OnInventoryUpdate",
    "OnInventoryOpen",
    "OnInventoryClose",
    "OnPlayerJoin",
    "OnPlayerLeave",
    "OnDeath",
    "OnRespawn",
    "OnEntityHealth",
    "OnEntityMetadata",
    "OnPlayerStatus",
    "OnNetworkPacket",
)

MccProtocolEventName = MccEventName

NO_PAYLOAD_EVENT_NAMES: frozenset[str] = frozenset(
    {"OnGameJoined", "OnWsConnectionClose", "OnDeath", "OnRespawn"},
)

MccProtocolLifecycleEventName = Literal[
    "open",
    "close",
    "error",
    "raw_frame_sent",
    "raw_frame_received",
    "raw_envelope",
    "raw_protocol_event",
    "unknown_protocol_event",
    "parsing_error",
]


def is_known_protocol_event_name(event_name: str) -> bool:
    return event_name in KNOWN_PROTOCOL_EVENT_NAMES


def parse_known_protocol_event(
    event_name: str,
    parsed_data: object,
    raw_data: str,
) -> Any:
    if event_name in NO_PAYLOAD_EVENT_NAMES:
        return None
    if event_name == "OnWsCommandResponse":
        return _parse_ws_command_response(parsed_data, raw_data)
    if event_name == "OnMccCommandResponse":
        return _parse_mcc_command_response(parsed_data, raw_data)
    return expect_json_object(parsed_data, f"{event_name} payload")


def _parse_ws_command_response(parsed_data: object, raw_data: str) -> OnWsCommandResponsePayload:
    payload = expect_json_object(parsed_data, "OnWsCommandResponse payload")
    success = expect_boolean(payload.get("success"), "OnWsCommandResponse.success", raw_data)
    request_id = expect_string(
        payload.get("requestId"),
        "OnWsCommandResponse.requestId",
        raw_data,
    )
    message_value = payload.get("message")
    message = (
        None
        if message_value is None
        else expect_string(message_value, "OnWsCommandResponse.message", raw_data)
    )
    return OnWsCommandResponsePayload(success=success, request_id=request_id, message=message)


def _parse_mcc_command_response(parsed_data: object, raw_data: str) -> OnMccCommandResponsePayload:
    payload = expect_json_object(parsed_data, "OnMccCommandResponse payload")
    command = expect_string(payload.get("command"), "OnMccCommandResponse.command", raw_data)
    status = expect_string(payload.get("status"), "OnMccCommandResponse.status", raw_data)
    result = expect_string(payload.get("result"), "OnMccCommandResponse.result", raw_data)
    return OnMccCommandResponsePayload(command=command, status=status, result=result)
