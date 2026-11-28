# Ant1p1d0r

**Ant1p1d0r** is a local-first hybrid moderation bot for Discord. It combines deterministic rules, an optional offline ONNX text classifier, per-user context analysis, per-guild policies, persistent moderation cases, staff actions, and a private REST API.

The project is in active MVP development. It is not yet a production-certified moderation service.

## Features

- Rule engine for invite links, URL floods, mention floods, oversized messages, and repeated-character spam.
- Optional offline ONNX classifier with configurable multiclass or multilabel output handling.
- Deterministic lexical fallback when model files are absent or inference fails.
- Context analysis for repeated messages and burst activity, with bounded in-memory state.
- Per-guild blocked domains, ignored channels, trusted roles, thresholds, and message limits.
- Explainable signals, bounded risk aggregation, moderation cases, warnings, and action audit log.
- SQLite persistence using WAL mode.
- Private FastAPI endpoints for cases, statistics, policy, warnings, and audit history.
- Discord slash commands for status, policy threshold, warnings, timeouts, and recent cases.
- Docker Compose deployment for the bot and API.
- GitHub Actions CI for lint and tests.

## Requirements

- Python 3.11+
- Discord application with Message Content Intent enabled.
- Bot permissions: View Channels and Read Message History. Manage Messages is needed only for explicitly enabled automatic deletion; Moderate Members is needed for staff-issued timeouts.

## Windows setup

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
```

Set `DISCORD_TOKEN` and replace `API_TOKEN` with a long random secret in `.env`. Never commit `.env`.

## Run locally

Run the bot and API in separate terminals:

```powershell
ant1p1d0r-bot
ant1p1d0r-api
```

The processes share the configured SQLite database. The API binds to `127.0.0.1:8080` by default.

## Local neural model

Install the optional runtime:

```powershell
python -m pip install -e ".[local-model]"
```

Set `LOCAL_MODEL_PATH`, `LOCAL_TOKENIZER_PATH`, `MODEL_LABELS`, and `MODEL_THRESHOLD`. See [Local ONNX model guide](docs/LOCAL_MODEL.md) and validate a model bundle before use:

```powershell
python scripts/inspect_model.py --model models/moderation.onnx --tokenizer models/tokenizer.json
```

Model files are intentionally excluded from Git. No paid inference API is required.

## Docker Compose

Create `.env` first, then run:

```powershell
docker compose up --build -d
docker compose logs -f
```

The API port is published on loopback only (`127.0.0.1:8080`). Put a reverse proxy with TLS and access controls in front of it if remote access is required. The database is stored in a named volume. If using a local model, mount the model files into `./models` and build an image with the optional runtime installed.

## API

All endpoints except `GET /health` require `Authorization: Bearer <API_TOKEN>`.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Liveness |
| GET | `/api/v1/cases` | List cases |
| GET | `/api/v1/cases/{guild_id}/{message_id}` | Case detail |
| GET | `/api/v1/statistics` | Action totals |
| GET | `/api/v1/guilds/{guild_id}/policy` | Read server policy |
| PATCH | `/api/v1/guilds/{guild_id}/policy` | Update server policy |
| GET | `/api/v1/guilds/{guild_id}/members/{user_id}/warnings` | Warning history |
| GET | `/api/v1/guilds/{guild_id}/actions` | Staff action audit log |

Policy updates validate threshold ordering and reject unknown fields. Lists for blocked domains, ignored channels, and trusted roles are scoped to a guild.

## Discord commands

- `/ant1p1d0r` — show bot mode and current policy summary.
- `/ant1p1d0r_policy` — change review threshold.
- `/mod_cases` — show recent detections to moderators.
- `/mod_warn` — record and optionally DM a warning.
- `/mod_timeout` — apply a moderator-authorized timeout.

The bot requires Message Content Intent to inspect ordinary message content. Enable it in the Discord Developer Portal and in the code configuration.

## Moderation design

`message → rules + local classifier + context + link analysis → risk score → policy decision → case store`

The score uses the strongest signal plus bounded corroboration, rather than blindly adding every detector score. The default mode is `review`; automatic deletion is disabled by default and requires an explicit policy opt-in, a high-confidence hard rule, and `MODERATION_MODE=enforce`.

Detections are indicators, not proof. Do not configure filters against protected traits or group membership. Tune rules against real server traffic and review false positives before enabling enforcement.

## Development

```powershell
pytest -q
ruff check .
```

See [Local ONNX model guide](docs/LOCAL_MODEL.md) for model compatibility and evaluation guidance.
