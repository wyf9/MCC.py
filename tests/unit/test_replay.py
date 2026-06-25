from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from mcc.protocol.client import MccProtocolClient
from tests.helpers.fake_transport import create_fake_transport_factory, flush

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "protocol"


def _load_fixture(name: str) -> list[dict[str, Any]]:
    return json.loads((FIXTURES_DIR / name).read_text(encoding="utf-8"))


@pytest.mark.asyncio
async def test_parses_event_payload_shapes_from_replay_fixture() -> None:
    harness = create_fake_transport_factory()
    client = MccProtocolClient(
        {"url": "ws://127.0.0.1:8043/", "web_socket_factory": harness.factory},
    )

    observed: dict[str, Any] = {}
    client.on("OnChatPublic", lambda payload: observed.__setitem__("OnChatPublic", payload))
    client.on(
        "OnInternalCommand", lambda payload: observed.__setitem__("OnInternalCommand", payload)
    )
    client.on("OnHeldItemChange", lambda payload: observed.__setitem__("OnHeldItemChange", payload))
    client.on("OnExplosion", lambda payload: observed.__setitem__("OnExplosion", payload))
    client.on("OnMapData", lambda payload: observed.__setitem__("OnMapData", payload))
    client.on("OnTitle", lambda payload: observed.__setitem__("OnTitle", payload))
    client.on("OnUpdateScore", lambda payload: observed.__setitem__("OnUpdateScore", payload))
    client.on("OnNetworkPacket", lambda payload: observed.__setitem__("OnNetworkPacket", payload))
    client.on("OnWsConnectionClose", lambda: observed.__setitem__("OnWsConnectionClose", True))

    fixtures = _load_fixture("websocketbot-1.21.11.json")

    await client.open()
    transport = harness.transports[0]

    for fixture in fixtures:
        transport.receive(json.dumps(fixture))
        await flush()

    chat_public = observed["OnChatPublic"]
    assert chat_public["sender"] == "PlayerName"
    assert chat_public["message"] == "Hello world"

    internal_command = observed["OnInternalCommand"]
    assert internal_command["commandName"] == "move"
    assert internal_command["commandParams"] == "north"

    assert observed["OnHeldItemChange"]["slot"] == 4
    assert observed["OnExplosion"]["recordcount"] == 12
    assert observed["OnMapData"]["mapColumnX"] == 0
    assert observed["OnMapData"]["colors"] == "AQID"
    assert observed["OnTitle"]["fadeOut"] == 20
    assert observed["OnTitle"]["json"] == "{}"
    assert observed["OnUpdateScore"]["objectiveDisplayName"] == "Health"
    assert observed["OnUpdateScore"]["value"] == 20
    assert observed["OnNetworkPacket"]["packetID"] == 42
    assert observed["OnNetworkPacket"]["data"] == "AAE="
    assert observed["OnNetworkPacket"]["isInbound"] is True
    assert observed["OnWsConnectionClose"] is True


@pytest.mark.asyncio
async def test_parses_captured_live_mcc_envelopes() -> None:
    harness = create_fake_transport_factory()
    client = MccProtocolClient(
        {"url": "ws://127.0.0.1:8043/", "web_socket_factory": harness.factory},
    )

    ws_responses: list[Any] = []
    mcc_responses: list[Any] = []
    raw_chat: dict[str, Any] = {}

    client.on("OnWsCommandResponse", lambda payload: ws_responses.append(payload))
    client.on("OnMccCommandResponse", lambda payload: mcc_responses.append(payload))
    client.on("OnChatRaw", lambda payload: raw_chat.update(payload))

    fixtures = _load_fixture("websocketbot-live-1.21.11.json")

    await client.open()
    transport = harness.transports[0]

    for fixture in fixtures:
        transport.receive(json.dumps(fixture))
        await flush()

    assert ws_responses[0].success is True
    assert ws_responses[0].message == "Authenticated"
    assert ws_responses[1].request_id == "d77cdb71-b9a6-4a01-b9aa-65a85130c671"
    assert ws_responses[1].message is None
    assert ws_responses[2].message == '{"username":"CursorBot"}'
    assert ws_responses[3].message == '{"protocolVersion":774}'
    assert mcc_responses[0].command == "help"
    assert mcc_responses[0].status == "Done"
    assert mcc_responses[0].result == ""
    assert raw_chat["text"] == "* CursorBot mcc_js_probe_1774466700445"
    assert raw_chat["json"] == "mcc_js_probe_1774466700445"
