# 事件接口

使用 `client.on(name, handler)`、`client.once(name, handler)` 或 `await client.wait_for(name, options)` 订阅。

```python
client.on("OnChatRaw", lambda payload: print(payload["text"]))
```

事件名保留 MCC 线协议名称（非 snake_case），如 `OnChatRaw`、`OnChatPublic` 等。

## 生命周期与协议

- `ready`
- `authenticated`
- `sessionChanged`
- `reconnectScheduled`
- `reconnectExhausted`
- `open`
- `close`
- `error`
- `rawFrameSent`
- `rawFrameReceived`
- `rawEnvelope`
- `rawProtocolEvent`
- `unknownProtocolEvent`
- `parsingError`
- `OnWsCommandResponse`
- `OnMccCommandResponse`
- `OnWsConnectionClose`
- `OnGameJoined`
- `OnDisconnect`

## 聊天与社交

- `OnChatPrivate`
- `OnChatPublic`
- `OnTeleportRequest`
- `OnChatRaw`
- `OnPlayerJoin`
- `OnPlayerLeave`

`OnChatPublic` 和 `OnChatPrivate` 使用 `sender` 字段，而非旧的 `username` 字段。

## 世界与游戏

- `OnBlockBreakAnimation`
- `OnEntityAnimation`
- `OnPlayerProperty`
- `OnServerTpsUpdate`
- `OnTimeUpdate`
- `OnEntityMove`
- `OnEntitySpawn`
- `OnEntityDespawn`
- `OnHeldItemChange`
- `OnHealthUpdate`
- `OnExplosion`
- `OnSetExperience`
- `OnGamemodeUpdate`
- `OnLatencyUpdate`
- `OnMapData`
- `OnTradeList`
- `OnTitle`
- `OnEntityEquipment`
- `OnEntityEffect`
- `OnScoreboardObjective`
- `OnUpdateScore`
- `OnInventoryUpdate`
- `OnInventoryOpen`
- `OnInventoryClose`
- `OnDeath`
- `OnRespawn`
- `OnEntityHealth`
- `OnEntityMetadata`
- `OnPlayerStatus`
- `OnNetworkPacket`
- `OnInternalCommand`

## 运行时说明

- `OnWsConnectionClose` 基于当前 MCC 源实现，并在 SDK 中类型化。
- 无 payload 的事件（`OnGameJoined`、`OnWsConnectionClose`、`OnDeath`、`OnRespawn`）在 `wait_for` 中返回 `None`。
- 调查 MCC 事件行为漂移时使用 `raw_protocol_event`；它会保留原始信封与解析后的 payload 一并发出。
