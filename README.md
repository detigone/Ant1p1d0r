# Ant1p1d0r

**Ant1p1d0r** is a local-first hybrid moderation bot for Discord. It combines deterministic rules, an offline Russian ONNX text classifier, per-user context analysis, per-guild policies, persistent moderation cases, staff actions, and a private REST API.

The project is in active MVP development. It is not yet a production-certified moderation service.

## Name lore

**A.N.T.1.P.1.D.0.R.** — *Automated Network Threat Inspection, Prevention, Intelligence, Detection, Observation & Response.*

A deliberately overengineered expansion for a deliberately unserious name. The digits **1** and **0** stand in for **I** and **O**.

## Features

- Rule engine for invite links, URL floods, mention floods, oversized messages, repeated-character spam, and high-confidence flood escalation.
- Local lexical classification for Russian and English insult, threat, scam, advertisement, and excessive-uppercase signals.
- Optional offline ONNX classifier, with a downloadable MIT-licensed Russian RuBERT-tiny model.
- Evaluation utility reporting precision, recall and F1 per model label against a local JSONL dataset.
- Context analysis for repeated messages and burst activity, with bounded in-memory state.
- Per-guild blocked domains, ignored channels, trusted roles, thresholds, and message limits.
- Explainable signals, bounded risk aggregation, moderation cases, case review, warnings, and action audit log.
- SQLite persistence using WAL mode and configurable data retention.
- Private FastAPI endpoints for cases, statistics, policy, reviews, warnings, and audit history.
- Discord slash commands for status, policy threshold, warnings, timeouts, case review, domain rules, channel exclusions, role exclusions, and auto-delete opt-in.
- Docker Compose deployment for the bot and API.
- GitHub Actions CI on Linux and Windows with Python 3.11 and 3.12.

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
python scripts/check_config.py
```

Set `DISCORD_TOKEN` and replace `API_TOKEN` with a long random secret in `.env`. Never commit `.env`.

## Download and evaluate the local model

```powershell
python -m pip install -e ".[local-model]"
python scripts/download_model.py
python scripts/inspect_model.py --model models/rubert-tiny-toxicity-int8.onnx --tokenizer models/tokenizer.json
python scripts/evaluate_model.py --model models/rubert-tiny-toxicity-int8.onnx --tokenizer models/tokenizer.json --dataset data/evaluation.jsonl
```

The model runs on CPU and does not call an inference API. Model files are excluded from Git. Read [the model guide](docs/LOCAL_MODEL.md) and evaluate false positives on server traffic before enabling enforcement.

## Run locally

Run the bot and API in separate terminals:

```powershell
ant1p1d0r-bot
ant1p1d0r-api
```

The processes share the configured SQLite database. The API binds to `127.0.0.1:8080` by default.

## Docker Compose

Create `.env` first, then run:

```powershell
docker compose up --build -d
docker compose logs -f
```

The API port is published on loopback only (`127.0.0.1:8080`). Put a reverse proxy with TLS and access controls in front of it if remote access is required. The database is stored in a named volume. Compose installs the optional ONNX runtime and mounts `./models` read-only.

## API

All endpoints except `GET /health` and `GET /ready` require `Authorization: Bearer <API_TOKEN>`.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | API liveness |
| GET | `/ready` | API and database readiness |
| GET | `/api/v1/cases` | List cases with review state |
| GET | `/api/v1/cases/{guild_id}/{message_id}` | Case detail |
| POST | `/api/v1/cases/{guild_id}/{message_id}/review` | Record moderator decision |
| GET | `/api/v1/statistics` | Detection and review metrics |
| GET | `/api/v1/guilds/{guild_id}/policy` | Read server policy |
| PATCH | `/api/v1/guilds/{guild_id}/policy` | Update server policy |
| GET | `/api/v1/guilds/{guild_id}/members/{user_id}/warnings` | Warning history |
| GET | `/api/v1/guilds/{guild_id}/actions` | Staff action audit log |

See [API reference](docs/API.md) for request schemas and examples.

## Discord commands

- `/ant1p1d0r` — show mode, policy and retention.
- `/ant1p1d0r_policy` — change review threshold.
- `/mod_cases` — show recent detections and review state.
- `/mod_review` — confirm a violation or dismiss a false positive.
- `/mod_warn` — record and optionally DM a warning.
- `/mod_timeout` — apply a moderator-authorized timeout.
- `/mod_domain` — manage blocked domains.
- `/mod_ignore_channel` — exclude or include a channel.
- `/mod_trust_role` — exclude or include a role.
- `/mod_autodelete` — opt in to high-confidence auto-deletion.

The bot requires Message Content Intent to inspect ordinary message content. Enable it in the Discord Developer Portal.

## Moderation design

`message → rules + local classifier + context + link analysis → risk score → policy decision → case store`

The score uses the strongest signal plus bounded corroboration, rather than blindly adding every detector score. The default mode is `review`; automatic deletion is disabled by default and requires an explicit policy opt-in, a high-confidence hard rule, and `MODERATION_MODE=enforce`.

Detections are indicators, not proof. Do not configure filters against protected traits or group membership. Tune rules against real server traffic and review false positives before enabling enforcement.

## Data retention

`CASE_RETENTION_DAYS` defaults to 180 days. A daily background task prunes old cases, reviews, warnings and action records. Create regular SQLite backups before changing retention settings.

## Development

```powershell
pytest -q
ruff check .
```

See [Local ONNX model guide](docs/LOCAL_MODEL.md) and [Operations guide](docs/OPERATIONS.md).
