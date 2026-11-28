# Ant1p1d0r

**Hybrid Discord moderation system** built around deterministic rules, a local text classifier, short-window context analysis, persistent moderation cases, and a private REST API.

The first release is intentionally review-first: it detects and records signals but does not automatically punish members. This lets the server tune thresholds against real traffic before enabling enforcement.

## Features

- Rule-based detection for URL floods, mention floods, oversized messages, and invite links.
- Offline lexical classifier for potential insults and promotional phrases.
- Context analysis for repeated messages and high message rate.
- Weighted risk score and explainable detection signals.
- SQLite case storage with no external database service required for development.
- FastAPI endpoints for cases and aggregate statistics.
- No paid AI API, no outbound model requests, and no required cloud inference.

## Requirements

- Python 3.11+
- A Discord bot application with the **Message Content Intent** enabled.

## Setup

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
```

Set `DISCORD_TOKEN` and a long random `API_TOKEN` in `.env`. Keep `.env` out of Git.

## Run

Start the Discord bot:

```powershell
ant1p1d0r-bot
```

Start the API in a second terminal:

```powershell
ant1p1d0r-api
```

Health check: `GET /health`

Authenticated endpoints (header `Authorization: Bearer <API_TOKEN>`):

- `GET /api/v1/cases?guild_id=<id>&limit=50`
- `GET /api/v1/statistics?guild_id=<id>`

## Moderation pipeline

`message → rules → local classifier → context → risk score → case store`

Every signal includes a category, score, reason, and source. The initial implementation uses a deterministic local classifier; the classifier interface is deliberately isolated so an optional ONNX model can be added later without changing the Discord event handler or API.

## Safety and operating mode

- Default mode is `review`.
- No message deletion, timeout, ban, or kick is performed in this bootstrap.
- Signals are evidence for moderator review, not proof of intent.
- Do not classify people based on protected traits or group membership.
- Configure server-specific rules only after reviewing false positives.

## Development

```powershell
pytest
ruff check .
```

## Project status

Early MVP bootstrap. Production deployment, per-guild configuration, richer multilingual classification, migrations, and dashboard are not implemented yet.
