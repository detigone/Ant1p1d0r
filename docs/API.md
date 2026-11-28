# REST API reference

Base URL defaults to `http://127.0.0.1:8080`.

All routes except `GET /health` and `GET /ready` require:

```http
Authorization: Bearer YOUR_API_TOKEN
```

The API token is configured through `API_TOKEN`. The server refuses protected requests while the placeholder value `change-me` is active.

## Health and readiness

```http
GET /health
GET /ready
```

Both are unauthenticated. `/health` reports API process liveness. `/ready` also verifies the SQLite connection. Neither endpoint proves that the Discord Gateway is connected.

## Cases

```http
GET /api/v1/cases?guild_id=123&limit=50
GET /api/v1/cases/{guild_id}/{message_id}
```

The list endpoint returns the newest cases first and includes review state. `limit` is restricted to 1–200.

## Review a case

```http
POST /api/v1/cases/{guild_id}/{message_id}/review
Content-Type: application/json

{
  "reviewer_id": 123456789,
  "decision": "confirmed",
  "note": "Checked against the server rules"
}
```

Allowed decisions: `confirmed` and `dismissed`. A later review replaces the previous decision for that case. The API records who reviewed it and when, and writes the adjudication to the action audit log.

## Statistics and audit history

```http
GET /api/v1/statistics?guild_id=123
GET /api/v1/guilds/{guild_id}/actions?limit=50
```

Statistics returns:

- `actions`: detector outcome counts (`log`, `review`, and other action values).
- `reviews`: moderator-confirmed and dismissed case counts.
- `reviewed_cases`: total cases with a moderator decision.
- `dismissal_rate`: dismissed / reviewed cases, or `null` before any cases have been reviewed.

The dismissal rate is a calibration signal, not a model accuracy score: reviewed cases are a moderator-selected sample, not a random test set. The action log records staff actions and case adjudication events.

## Guild policy

```http
GET /api/v1/guilds/{guild_id}/policy
PATCH /api/v1/guilds/{guild_id}/policy
```

Example patch:

```json
{
  "review_threshold": 0.6,
  "max_urls": 2,
  "blocked_domains": ["example.invalid", "spam.invalid"],
  "ignored_channels": [111111111111111111],
  "trusted_roles": [222222222222222222],
  "auto_delete": false
}
```

Only supplied fields are changed. Unknown fields are rejected. Thresholds must satisfy `log_threshold <= review_threshold <= delete_threshold`. At most 100 blocked domains, ignored channels, or trusted roles can be supplied in one patch.

## Warnings

```http
GET /api/v1/guilds/{guild_id}/members/{user_id}/warnings
```

Returns the warning count and recent warning records.

## Example PowerShell request

```powershell
$headers = @{ Authorization = "Bearer $env:API_TOKEN" }
Invoke-RestMethod -Uri "http://127.0.0.1:8080/api/v1/cases?limit=20" -Headers $headers
```

Do not expose the API publicly without TLS, a reverse proxy, firewall restrictions, and secret rotation. The bearer token grants broad read/write access to the API.
