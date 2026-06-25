# MCC.py

[English](README.en.md) | **简体中文**

> ⚠️ 实验性项目：正在开发中，尚未发布到 PyPI，请从源码安装。

MCC.py 是 [MCC.js](https://github.com/milutinke/MCC.js) 的 Python 移植版 —— 面向 Minecraft Console Client (MCC) WebSocket 机器人的类型化 asyncio WebSocket SDK。

## 功能

- 类型化的 `MccClient` 高层客户端
- 低层 `MccProtocolClient` 用于原始协议访问
- 覆盖当前 MCC WebSocket 命令与事件，包括：
  - `SendPrivateMessage`
  - `GetItemTypeMappings`
  - `GetEntityTypeMappings`
  - `OnMccCommandResponse`
  - `OnWsConnectionClose`
- 基于 asyncio 的标准 WebSocket 传输

## MCC 端配置

配置并加载 MCC 的 WebSocket 机器人。此步骤在 MCC 本体（一个 C# 程序）中执行，因此代码为 C# —— MCC.py 是通过 WebSocket 连接到该机器人的客户端，不参与此配置步骤：

```csharp
MCC.LoadBot(new WebSocketBot("127.0.0.1", 8043, "CHANGE_THIS_PASSWORD"));
```

在 MCC 中执行 `script ChatBots/WebSocketBot.cs` 加载脚本。机器人监听根路径，例如 `ws://127.0.0.1:8043/`。

MCC 聊天机器人（Chat Bots）的中文文档与编写指南：
- https://mccteam.github.io/l10n/zh-Hans/guide/chat-bots.html
- https://mccteam.github.io/l10n/zh-Hans/guide/creating-bots.html

## 安装

需要本机有 MCC 并加载 WebSocketBot。

```bash
git clone https://github.com/wyf9/MCC.py.git
cd MCC.py
uv sync
```

## 快速开始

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

所有命令包装方法均为 `async`，需 `await`。事件监听器 `on/once/off` 是同步的；`connect/disconnect/send_chat/send_mcc_command/send_private_message/get_*/set_*` 等均为异步。

## 示例：低层协议客户端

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

## 注意事项

- `send_mcc_command()` 内部串行化，因为 `OnMccCommandResponse` 不带请求 ID。
- 当前 MCC 线格式使用 `OnWsCommandResponse.message`，而非 `result`。
- `OnChatPublic` 和 `OnChatPrivate` 使用 `sender` 字段。
- 使用 `get_item_type_mappings()` 和 `get_entity_type_mappings()` 代替硬编码的数值表。

## 文档

- [使用指南](docs/README.md)
- [命令接口](docs/Commands.md)
- [事件接口](docs/Events.md)

## 许可证

`LGPL-3.0-only`。上游 MCC.js 的 `package.json` 声明为 `LGPL-2.0-only`，但其仓库中实际发布的 `LICENSE.md` 文件内容为 LGPL-3.0 正文（存在不一致）。本项目采用 LGPL-3.0：`LICENSE` 文件为 LGPL-3.0 全文，`pyproject.toml` 声明 `license = "LGPL-3.0-only"`。
