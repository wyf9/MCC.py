from __future__ import annotations

import asyncio

import pytest

from mcc.core.errors import MccTransportClosedError
from mcc.protocol.client import MccProtocolClient
from tests.helpers.fake_transport import (
    create_fake_transport_factory,
    make_envelope,
    parse_sent_frame,
)


@pytest.mark.asyncio
async def test_correlates_structured_command_responses_by_request_id() -> None:
    harness = create_fake_transport_factory()
    client = MccProtocolClient(
        {"url": "ws://127.0.0.1:8043/", "web_socket_factory": harness.factory},
    )

    open_task = asyncio.create_task(client.open())
    await asyncio.sleep(0)
    await open_task

    transport = harness.transports[0]
    response_promise = asyncio.create_task(client.send_command("GetUsername"))
    await asyncio.sleep(0)

    sent = parse_sent_frame(transport.sent_frames[0])
    transport.receive(
        make_envelope(
            "OnWsCommandResponse",
            {
                "success": True,
                "requestId": sent["requestId"],
                "message": '{"username":"CursorBot"}',
            },
        ),
    )

    response = await response_promise
    assert response.success is True
    assert response.request_id == sent["requestId"]
    assert response.message == '{"username":"CursorBot"}'

    await client.close()


@pytest.mark.asyncio
async def test_rejects_pending_requests_when_socket_closes() -> None:
    harness = create_fake_transport_factory()
    client = MccProtocolClient(
        {"url": "ws://127.0.0.1:8043/", "web_socket_factory": harness.factory},
    )

    await client.open()
    transport = harness.transports[0]

    response_promise = asyncio.create_task(client.send_command("GetUsername"))
    await asyncio.sleep(0)
    transport.server_close(1006, "transport gone", clean=False)

    with pytest.raises(MccTransportClosedError):
        await response_promise
