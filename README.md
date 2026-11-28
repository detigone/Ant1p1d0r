# Ant1p1d0r

**Hybrid Discord moderation system** combining deterministic rules, an optional offline ONNX text classifier, short-window context analysis, persistent moderation cases, and a private REST API.

## Current capabilities

- Rule-based detection: invite links, URL floods, mention floods, oversized messages, repeated characters.
- Optional local ONNX text classifier with deterministic lexical fallback.
- Context analysis for repeated messages and burst activity.
- Domain blocklist analyzer with proper hostname boundary matching.
- Explainable signals and calibrated risk aggregation (strongest signal plus bounded corroboration).
- Per-guild policy persistence in SQLite.
- Warnings and action audit storage.
- Authenticated FastAPI endpoints for cases, statistics, policy and warning counts.
- Discord slash commands for status and review-threshold configuration.
- GitHub Actions CI for lint and tests.

## Requirements

- Python 3.11+
- Discord application with Message Content Intent enabled.
- Bot permissions: View Channels, Read Message History; Manage Messages only if controlled auto-delete is explicitly enabled.

## Windows setup

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
```

Set `DISCORD_TOKEN` and a long random `API_TOKEN` in `.env`. Never commit `.env`.

Optional ONNX runtime:

```powershell
python -m pip install -e ".[local-model]"
```

Set `LOCAL_MODEL_PATH` and `LOCAL_TOKENIZER_PATH` to a compatible model and its tokenizer JSON. Model files stay on the host. Supported labels include `spam`, `toxicity`, `toxic`, `insult`, and `advertisement`.

## Run

```powershell
ant1p1d0r-bot
ant1p1d0r-api
```

The bot and API are separate processes sharing the same SQLite database. Health endpoint: `GET /health`.

## API

All endpoints except `/health` require `Authorization: Bearer <API_TOKEN>`.

- `GET /api/v1/cases?guild_id=<id>&limit=50`
- `GET /api/v1/statistics?guild_id=<id>`
- `GET /api/v1/guilds/{guild_id}/policy`
- `PATCH /api/v1/guilds/{guild_id}/policy`
- `GET /api/v1/guilds/{guild_id}/members/{user_id}/warnings`

Policy updates are validated; threshold order must remain log ≤ review ≤ delete.

## Operating model

`Discord event → normalization → rules + local classifier + context + link analysis → risk score → review/log/action policy → case store`

Default mode is `review`. Automated deletion is opt-in and requires a high-confidence hard rule. The model is advisory; it is not allowed to infer violations from identity or protected characteristics. Signals should be calibrated on representative server traffic before enabling enforcement.

## Development

```powershell
pytest -q
ruff check .
```

## Limitations

This is an actively developed MVP, not yet a production-ready hosted service. Remaining work includes richer multilingual model evaluation, per-guild allowlists and blocked-domain management UI, moderation queue actions, rate-limit hardening, database migrations, and deployment documentation.
