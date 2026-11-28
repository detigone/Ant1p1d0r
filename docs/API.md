# REST API reference

Base URL defaults to `http://127.0.0.1:8080`.

All routes except `GET /health` require:

```http
Authorization: Bearer YOUR_API_TOKEN
```

The API token is configured through `API_TOKEN`. The server refuses protected requests while the placeholder value `change-me` is active.

## Health

```http
GET /health
```

No authentication. Returns service liveness only; it does not prove that Discord Gateway is connected.

## Cases

```http
GET /api/v1/cases?guild_id=123&limit=50
GET /api/v1/cases/{guild_id}/{message_id}
```

The list endpoint returns the newest cases first. `limit` is restricted to 1–200. Case details include the latest moderator review, if one exists.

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

Allowed decisions: `confirmed` and `dismissed`. A later review replaces the previous decision for that case. The API records who reviewed it and when.

## Statistics and audit history

```http
GET /api/v1/statistics?guild_id=123
GET /api/v1/guilds/{guild_id}/actions?limit=50
```

Statistics aggregate detector outcomes. The action log records staff actions and case adjudication events.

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

Only supplied fields are changed. Unknown fields are rejected. Thresholds must satisfy:

```text
log_threshold <= review_threshold <= delete_threshold
```

Limits: at most 100 blocked domains, ignored channels, or trusted roles per patch. The bot reads the current policy when each message arrives.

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
