# MCC.py

Python port of MCC.js — the typed WebSocket SDK for the Minecraft Console Client (MCC) WebSocket bot. This file orients AI agents and maintainers to the project. Version `0.1.0` is a port of MCC.js `2.0.0`.

## Tech stack

- Package manager: `uv` (uv 0.9.28 available).
- Language: Python 3.13.3 (`requires-python = ">=3.13"`).
- Async runtime: `asyncio`.
- WebSocket library: `websockets>=13.0` (runtime dependency).
- Build backend: `hatchling` (src layout, `src/mcc/`).
- Dev tooling: `pytest>=8` + `pytest-asyncio>=0.24` (asyncio_mode = "auto"), `ruff>=0.8` (lint + format, line-length 100), `mypy>=1.13` (strict).

## Common commands

- `uv sync` — install dependencies (creates `.venv`).
- `uv run pytest` — run the test suite.
- `uv run ruff check src tests` — lint.
- `uv run ruff format src tests` — format.
- `uv run mypy src/mcc` — type check.
- `uv build` — build sdist + wheel into `dist/`.

## Project structure

Source lives under `src/mcc/` (src layout). Layout:

- `core/` — errors, JSON validation, logger, typed event emitter.
- `types/protocol.py` — enums (`StrEnum`/`IntFlag`), `TypedDict` payload shapes, dataclasses (`CloseInfo`, `OnWsCommandResponsePayload`, `OnMccCommandResponsePayload`, `RawProtocolEnvelope`, `RawProtocolEvent`), `MccEventName` `Literal`, `MCC_EVENT_PAYLOAD_TYPES`.
- `runtime/websocket.py` — `Transport` Protocol, `WebSocketFactory`, `TimerApi`/`AsyncioTimerApi`, `default_web_socket_factory` (websockets-backed), `create_mcc_url`, `TransportClosed`, `CloseInfo`.
- `protocol/`
  - `events.py` — `KNOWN_PROTOCOL_EVENT_NAMES`, `parse_known_protocol_event`.
  - `commands.py` — `command_definitions` registry, `ProtocolCommandDefinition`.
  - `client.py` — `MccProtocolClient` low-level async client.
- `client.py` — `MccClient` high-level client (auth, session, reconnect, typed command methods, serialized `send_mcc_command` queue).
- `__init__.py` — public re-exports.
- `tests/` — pytest-asyncio tests with a `FakeTransport`, replay fixtures.

Other files at the repo root: `pyproject.toml`, `LICENSE`, `README.md`, `AGENTS.md`, `docs/` (README.md, Commands.md, Events.md).

## Architecture & design

- **Async mapping:** JS Promises -> `asyncio`. `connect/open/send_command/send_chat` are `async`. Event listeners are SYNC (called inline from the reader loop); `wait_for` is async and returns the single payload (or `None` for no-payload events).
- **Transport:** a `Transport` Protocol with async `connect/recv/send` and sync `close`; the default factory wraps the `websockets` library; tests use a `FakeTransport` backed by `asyncio.Queue`. The protocol client runs a reader task that calls `_handle_message` synchronously per frame.
- **Request correlation:** `send_command` creates an `asyncio.Future` keyed by `request_id`; `OnWsCommandResponse` resolves it; `asyncio.wait_for` enforces timeout -> `MccTimeoutError`. On transport close, all pending futures are rejected with `MccTransportClosedError`.
- **Reconnect:** `MccClient` injects a `TimerApi` (default `AsyncioTimerApi`); on unexpected close it schedules `connect()` after `delay_ms`. `MccProtocolClient` itself does NOT reconnect.
- **Enums:** wire format is the STRING name (e.g. `"MainHand"`); Python uses `enum.StrEnum` so `json.dumps(Hand.MAIN_HAND) == '"MainHand"'`. `CommandBlockFlags` is `enum.IntFlag` (bitmask on the wire).
- **Wire format:** outgoing frames are `{"command":..., "requestId":..., "parameters":[...]}`. Incoming frames are `{"event":..., "data": "<stringified-json or N/A>"}`. `data == "N/A"` means no payload.
- **No legacy:** MCC.js contained a dead OOP layer (`ChatBot.ts`, `Commands/*`, `MccTypes/*`, `Logging/*`, `Options.ts`, `States.ts`, `DisconnectCodes.ts`) that was not exported/tested and referenced methods not present on the new client. MCC.py does NOT port it. Only the typed SDK (`index.ts` exports) is ported.

## Migration source

- MCC.js is vendored at `temp_res/milutinke/MCC.js/` (NOT committed; gitignored). This is the primary reference for behavior and the typed SDK surface.
- MCC C# source (the WebSocket bot server) is at `temp_res/MCCTeam/Minecraft-Console-Client/`.
- The MCC chatbot-authoring skill is at `temp_res/MCCTeam/Minecraft-Console-Client/.skills/mcc-chatbot-authoring/SKILL.md`.
- Note: 本机无 C# 环境，不需要构建/测试 MCC 本体，只迁移 SDK。

## Constraints

- 不提交 `temp_res/`（已 gitignore）。
- 不写 summary 文件。
- 保持忠实于 MCC.js typed SDK 行为；不引入新功能。
- 代码无注释（除非不可避免）。
- snake_case 命名；每个模块顶部 `from __future__ import annotations`；ruff line-length 100；mypy strict。
- README/docs 用简体中文（代码标识符与技术术语保留英文）；本文件（AGENTS.md）用英文以便 agent 阅读。

## License note

`LGPL-3.0-only`. Upstream MCC.js `package.json` declares `LGPL-2.0-only`, but the shipped `LICENSE.md` file actually contains the LGPL-3.0 text (a discrepancy). For MCC.py: the LICENSE file copies the upstream LGPL-3.0 text verbatim, and `pyproject.toml` declares `license = "LGPL-3.0-only"` to match the actual file. The maintainer should decide whether to align the declaration upstream or here.

## Links

- MCC.js (upstream): https://github.com/milutinke/MCC.js
- MCC (Minecraft Console Client): https://github.com/MCCTeam/Minecraft-Console-Client
- MCC 中文文档: https://mccteam.github.io/l10n/zh-Hans/guide/
- WebSocket bot docs: https://mccteam.github.io/l10n/zh-Hans/guide/chat-bots.html
- Creating bots: https://mccteam.github.io/l10n/zh-Hans/guide/creating-bots.html
