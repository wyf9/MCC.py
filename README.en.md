# MCC.py

**English** | [简体中文](README.md)

> ⚠️ Experimental: This project is under active development and is not yet published to PyPI. Install from source.

MCC.py is a Python port of [MCC.js](https://github.com/milutinke/MCC.js) — a typed asyncio WebSocket SDK for the Minecraft Console Client (MCC) WebSocket bot.

## Features

- Typed high-level `MccClient`
- Low-level `MccProtocolClient` for raw protocol access
- Coverage of current MCC WebSocket commands and events, including:
  - `SendPrivateMessage`
  - `GetItemTypeMappings`
  - `GetEntityTypeMappings`
  - `OnMccCommandResponse`
  - `OnWsConnectionClose`
- Standard WebSocket transport built on asyncio

## MCC setup

Configure and load MCC's WebSocket bot. This step runs inside MCC itself (a C# application), so the snippet below is C# — MCC.py is the client that connects to this bot over WebSocket and is not involved in this configuration step:

```csharp
MCC.LoadBot(new WebSocketBot("127.0.0.1", 8043, "CHANGE_THIS_PASSWORD"));
```

Load the script in MCC with `script ChatBots/WebSocketBot.cs`. The bot listens at the root endpoint, e.g. `ws://127.0.0.1:8043/`.

MCC chat-bot documentation and authoring guide:
- https://mccteam.github.io/l10n/zh-Hans/guide/chat-bots.html
- https://mccteam.github.io/l10n/zh-Hans/guide/creating-bots.html

## Installation

Requires a local MCC instance with the WebSocketBot loaded.

```bash
git clone https://github.com/wyf9/MCC.py.git
cd MCC.py
uv sync
```

## Quick start

```python
import asyncio
from mcc import MccClient, create_mcc_url

async def main() -> None:
    client = MccClient(
        url=create_mcc_url(),
        password="CHANGE_THIS_PASSWORD",
        session_id="example-bot",
        reconnect={"attempts": 3, "delay_ms": 1000},
    )
    client.on("ready", lambda: print("connected"))
    client.on("OnChatRaw", lambda payload: print(payload["text"]))

    await client.connect()
    username = await client.get_username()
    protocol_version = await client.get_protocol_version()
    item_mappings = await client.get_item_type_mappings()
    print({"username": username, "protocol_version": protocol_version, "item_count": len(item_mappings)})

    await client.send_chat("hello from mcc.py")
    await client.send_private_message("PlayerName", "private hello")
    response = await client.send_mcc_command("help")
    print(response.status, response.result)
    await client.disconnect()

asyncio.run(main())
```

All command wrapper methods are `async` and must be `await`ed. Event listeners `on/once/off` are synchronous; `connect/disconnect/send_chat/send_mcc_command/send_private_message/get_*/set_*` and similar are async.

## Example: low-level protocol client

```python
import asyncio
from mcc import MccProtocolClient, create_mcc_url

async def main() -> None:
    client = MccProtocolClient(url=create_mcc_url())
    client.on("raw_protocol_event", lambda event: print(event.event, event.data))
    await client.open()
    auth = await client.send_command("Authenticate", ["CHANGE_THIS_PASSWORD"])
    print(auth)
    session = await client.send_command("ChangeSessionId", ["low-level-demo"])
    print(session)
    username = await client.send_command("GetUsername")
    print(username.message)
    await client.close()

asyncio.run(main())
```

## Notes

- `send_mcc_command()` is serialized internally because `OnMccCommandResponse` carries no request ID.
- The current MCC wire format uses `OnWsCommandResponse.message`, not `result`.
- `OnChatPublic` and `OnChatPrivate` use the `sender` field.
- Use `get_item_type_mappings()` and `get_entity_type_mappings()` instead of hard-coded numeric tables.

## Documentation

- [Guide](docs/README.md) (中文)
- [Commands](docs/Commands.md) (中文)
- [Events](docs/Events.md) (中文)

## License

`LGPL-3.0-only`. The upstream MCC.js `package.json` declares `LGPL-2.0-only`, but the `LICENSE.md` file actually shipped in its repository contains the LGPL-3.0 text (a discrepancy). MCC.py adopts LGPL-3.0: the `LICENSE` file copies the LGPL-3.0 text verbatim, and `pyproject.toml` declares `license = "LGPL-3.0-only"`.
