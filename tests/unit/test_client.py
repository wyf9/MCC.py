from __future__ import annotations

import asyncio

import pytest

from mcc.client import MccClient
from tests.helpers.fake_transport import (
    FakeTransport,
    ManualTimerApi,
    create_fake_transport_factory,
    flush,
    make_envelope,
    parse_sent_frame,
)


async def _complete_handshake(transport: FakeTransport, auth_frame: dict[str, object]) -> None:
    transport.receive(
        make_envelope(
            "OnWsCommandResponse",
            {
                "success": True,
                "requestId": auth_frame["requestId"],
                "message": "Authenticated",
            },
        ),
    )
    await flush()
    if len(transport.sent_frames) > 1:
        session_frame = parse_sent_frame(transport.sent_frames[1])
        session_id = session_frame["parameters"][0]
        transport.receive(
            make_envelope(
                "OnWsCommandResponse",
                {
                    "success": True,
                    "requestId": session_frame["requestId"],
                    "message": f"Session renamed to {session_id}",
                },
            ),
        )


@pytest.mark.asyncio
async def test_authenticates_and_applies_session_id_during_connect() -> None:
    harness = create_fake_transport_factory()
    client = MccClient(
        {
            "url": "ws://127.0.0.1:8043/",
            "password": "secret",
            "session_id": "sdk-bot",
            "web_socket_factory": harness.factory,
        },
    )

    connect_promise = asyncio.create_task(client.connect())
    await flush()

    transport = harness.transports[0]
    auth_frame = parse_sent_frame(transport.sent_frames[0])
    assert auth_frame["command"] == "Authenticate"
    assert auth_frame["parameters"] == ["secret"]

    transport.receive(
        make_envelope(
            "OnWsCommandResponse",
            {
                "success": True,
                "requestId": auth_frame["requestId"],
                "message": "Authenticated",
            },
        ),
    )
    await flush()

    rename_frame = parse_sent_frame(transport.sent_frames[1])
    assert rename_frame["command"] == "ChangeSessionId"
    assert rename_frame["parameters"] == ["sdk-bot"]

    transport.receive(
        make_envelope(
            "OnWsCommandResponse",
            {
                "success": True,
                "requestId": rename_frame["requestId"],
                "message": "Session renamed to sdk-bot",
            },
        ),
    )

    await connect_promise
    assert client.is_connected()


@pytest.mark.asyncio
async def test_serializes_plain_text_mcc_commands() -> None:
    harness = create_fake_transport_factory()
    client = MccClient(
        {
            "url": "ws://127.0.0.1:8043/",
            "password": "secret",
            "session_id": "sdk-bot",
            "web_socket_factory": harness.factory,
        },
    )

    connect_promise = asyncio.create_task(client.connect())
    await flush()

    transport = harness.transports[0]
    auth_frame = parse_sent_frame(transport.sent_frames[0])
    await _complete_handshake(transport, auth_frame)
    await connect_promise

    first = asyncio.create_task(client.send_mcc_command("help"))
    second = asyncio.create_task(client.send_mcc_command("move north"))
    await flush()

    assert transport.sent_frames[2] == "/help"
    assert len(transport.sent_frames) == 3

    transport.receive(
        make_envelope(
            "OnMccCommandResponse",
            {"command": "help", "status": "Done", "result": ""},
        ),
    )
    await flush()

    assert transport.sent_frames[3] == "/move north"

    transport.receive(
        make_envelope(
            "OnMccCommandResponse",
            {"command": "move north", "status": "Done", "result": ""},
        ),
    )

    first_response = await first
    second_response = await second
    assert first_response.command == "help"
    assert first_response.status == "Done"
    assert second_response.command == "move north"
    assert second_response.status == "Done"


@pytest.mark.asyncio
async def test_reconnects_with_same_handshake_policy_after_unexpected_close() -> None:
    timer_api = ManualTimerApi()
    harness = create_fake_transport_factory()
    reconnect_events: list[dict[str, int]] = []
    client = MccClient(
        {
            "url": "ws://127.0.0.1:8043/",
            "password": "secret",
            "session_id": "sdk-bot",
            "reconnect": {"attempts": 1, "delay_ms": 100},
            "timer_api": timer_api,
            "web_socket_factory": harness.factory,
        },
    )

    client.on("reconnect_scheduled", lambda event: reconnect_events.append(event))

    connect_promise = asyncio.create_task(client.connect())
    await flush()

    first_transport = harness.transports[0]
    auth_frame = parse_sent_frame(first_transport.sent_frames[0])
    await _complete_handshake(first_transport, auth_frame)
    await connect_promise

    ready_again = asyncio.create_task(client.wait_for("ready", {"timeout_ms": 1000}))
    first_transport.server_close(1006, "dropped", clean=False)
    await flush()

    assert reconnect_events == [{"attempt": 1, "delay_ms": 100}]

    await timer_api.advance()
    await flush()

    second_transport = harness.transports[1]
    second_transport.receive(
        make_envelope(
            "OnWsCommandResponse",
            {
                "success": True,
                "requestId": parse_sent_frame(second_transport.sent_frames[0])["requestId"],
                "message": "Authenticated",
            },
        ),
    )
    await flush()

    second_transport.receive(
        make_envelope(
            "OnWsCommandResponse",
            {
                "success": True,
                "requestId": parse_sent_frame(second_transport.sent_frames[1])["requestId"],
                "message": "Session renamed to sdk-bot",
            },
        ),
    )

    await ready_again


@pytest.mark.asyncio
async def test_sends_change_session_id_only_when_explicitly_requested() -> None:
    harness = create_fake_transport_factory()
    client = MccClient(
        {
            "url": "ws://127.0.0.1:8043/",
            "password": "secret",
            "web_socket_factory": harness.factory,
        },
    )

    connect_promise = asyncio.create_task(client.connect())
    await flush()

    transport = harness.transports[0]
    auth_frame = parse_sent_frame(transport.sent_frames[0])
    await _complete_handshake(transport, auth_frame)
    await connect_promise

    session_changed = asyncio.create_task(
        client.wait_for("session_changed", {"timeout_ms": 1000}),
    )
    rename_promise = asyncio.create_task(client.change_session_id("sdk-bot"))
    await flush()

    rename_frame = parse_sent_frame(transport.sent_frames[1])
    assert rename_frame["command"] == "ChangeSessionId"
    assert rename_frame["parameters"] == ["sdk-bot"]

    transport.receive(
        make_envelope(
            "OnWsCommandResponse",
            {
                "success": True,
                "requestId": rename_frame["requestId"],
                "message": "Session renamed to sdk-bot",
            },
        ),
    )

    await rename_promise
    session_id = await session_changed
    assert session_id == "sdk-bot"
