# 命令接口

`MccClient` 暴露当前 MCC WebSocket 命令的类型化包装。低层等价物为 `protocol_client.send_command(name, parameters)`。

> 所有命令方法均为 `async`，需 `await`。

## 连接与控制台

- `await authenticate(password)`
- `await change_session_id(session_id)`
- `await log_to_console(message)`
- `await log_debug_to_console(message)`
- `await log_to_console_translated(message)`
- `await log_debug_to_console_translated(message)`
- `await reconnect_to_server(extra_attempts=None, delay_seconds=None)`
- `await disconnect_and_exit()`
- `await run_script(file_name)`

## 聊天与消息

- `await send_chat(message)`
- `await send_mcc_command(command)`
- `await send_private_message(player_name, message)`
- `await get_max_chat_message_length()`

## 世界/玩家/移动

- `await get_terrain_enabled()`
- `await set_terrain_enabled(enabled)`
- `await get_entity_handling_enabled()`
- `await sneak(enabled)`
- `await send_entity_action(action_type)`
- `await dig_block(location, direction=None)`
- `await set_slot(slot)`
- `await get_world()`
- `await get_entities()`
- `await get_players_latency()`
- `await get_current_location()`
- `await move_to_location(location, allow_unsafe=None, min_distance=None)`
- `await client_is_moving()`
- `await look_at_location(location)`
- `await get_timestamp()`
- `await get_server_port()`
- `await get_server_host()`
- `await get_username()`
- `await get_gamemode()`
- `await get_yaw()`
- `await get_pitch()`
- `await get_user_uuid()`
- `await get_online_players()`
- `await get_online_players_with_uuid()`
- `await get_server_tps()`
- `await respawn()`
- `await get_protocol_version()`

## 实体与交互

- `await interact_entity(entity_id, interact_type, hand=None)`
- `await send_animation(hand=None)`
- `await send_place_block(location, direction, hand=None)`
- `await use_item_in_hand()`

## 物品栏与窗口

- `await creative_give(type, count, damage=None)`
- `await creative_delete(slot)`
- `await get_inventory_enabled()`
- `await get_player_inventory()`
- `await get_inventories()`
- `await window_action(window_id, slot_id, mouse_button, action_type, item=None)`
- `await change_slot(slot)`
- `await get_current_slot()`
- `await clear_inventories()`
- `await update_sign(location, lines, front_text=None)`
- `await select_trade(trade_index)`
- `await update_command_block(location, command, mode, flags, name=None)`
- `await close_inventory(inventory_id)`

## 映射表与枚举友好输入

当前 MCC 运行时将许多枚举类值序列化为名称字符串。SDK 对类型化枚举输入接受字符串名称，并暴露运行时映射命令用于版本敏感的 ID：

- `await get_item_type_mappings()`
- `await get_entity_type_mappings()`

当你需要跨协议版本稳定的物品或实体标识符时，请使用映射表而非硬编码的数值表。

## 低层访问

如果需要尚未包装的命令，使用：

```python
response = await client.protocol_client.send_command("GetUsername")
```

命令 schema 以 `command_definitions` 导出。
