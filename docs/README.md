# MCC.py 使用指南

## 公共 API

本包导出两层客户端：

- `MccClient`
  - 类型化的高层命令方法
  - 类型化的事件订阅
  - 重连策略
  - 纯文本聊天与串行化的 MCC 斜杠命令支持
- `MccProtocolClient`
  - 原始 WebSocket 传输生命周期
  - 原始帧与信封事件
  - 显式的 `send_command()` 与 `send_plain_text()` 原语

关键辅助函数与类型（从 `mcc` 根导入）：

- `create_mcc_url(host="127.0.0.1", port=8043, secure=False)`
- `command_definitions`
- `KNOWN_PROTOCOL_EVENT_NAMES`
- 协议/事件 payload 类型

## 基本连接

```python
import asyncio
from mcc import MccClient, create_mcc_url

async def main() -> None:
    client = MccClient(
        url=create_mcc_url(),
        password="CHANGE_THIS_PASSWORD",
        reconnect={"attempts": 3, "delay_ms": 1000},
    )

    client.on("ready", lambda: print("ready"))
    client.on("OnChatRaw", lambda payload: print(payload["text"]))

    await client.connect()

asyncio.run(main())
```

## 事件模型

使用 `on()`、`once()` 或 `await wait_for()` 订阅类型化事件：

```python
payload = await client.wait_for("OnMccCommandResponse", timeout_ms=5000)
```

`wait_for` 是异步的，返回单个 payload；无 payload 的事件（如 `OnGameJoined`、`OnWsConnectionClose`、`OnDeath`、`OnRespawn`）返回 `None`。

低层客户端上提供的前向兼容钩子：

- `raw_frame_sent`
- `raw_frame_received`
- `raw_envelope`
- `raw_protocol_event`
- `unknown_protocol_event`
- `parsing_error`

## 纯文本 vs 协议命令

- `await client.send_chat("hello")`
  - 通过 socket 发送纯文本
  - MCC 将其转发到游戏内聊天
- `await client.send_mcc_command("help")`
  - 发送 `/help`
  - 等待 `OnMccCommandResponse`
  - 内部串行化（因为协议不为纯文本 MCC 命令携带请求 ID）
- `await client.protocol_client.send_command("GetUsername")`
  - 原始协议命令路径
  - 由 `OnWsCommandResponse` 解析

## 运行时注意事项

- WebSocket 端点是根路径，不是 `/mcc`。
- `OnWsCommandResponse` 返回 `message`，而非 `result`。
- `OnChatPublic` 和 `OnChatPrivate` 使用 `sender` 字段，而非旧的 `username` 字段。

## 验证命令

```bash
uv run ruff check src tests
uv run pytest
uv run ty check src/mcc
uv build
```
