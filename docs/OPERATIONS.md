# Operations and deployment

## Discord application

Enable the privileged **Message Content Intent** in the Discord Developer Portal. The bot also enables it in its Gateway intents.

Grant only the permissions required by enabled features:

- View Channels
- Read Message History
- Manage Messages (only for high-confidence automatic deletion)
- Moderate Members (for staff-issued timeouts)

Do not grant Administrator.

## Safe rollout

1. Deploy with `MODERATION_MODE=review`.
2. Collect detections during representative server traffic.
3. Review cases and mark them confirmed or dismissed.
4. Inspect the review dismissal rate through `GET /api/v1/statistics`.
5. Tune per-guild thresholds and detector settings.
6. Enable automatic deletion only after false positives are understood.
7. Keep the bot in review mode for categories that are not reliably detected.

Automatic deletion requires all three conditions: `MODERATION_MODE=enforce`, guild policy `auto_delete=true`, and a high-confidence hard rule whose score reaches the configured delete threshold. Neural or lexical classification alone cannot trigger automatic deletion.

## Data and retention

SQLite is stored at `DATABASE_PATH`. The database uses WAL mode. Bot and API processes can share the same database file when they run on the same host and filesystem.

`CASE_RETENTION_DAYS` defaults to 180. A daily bot task prunes old cases, case reviews, warnings and action records. This is a global retention policy, not a per-server setting.

Create a consistent database backup:

```powershell
python scripts/backup_db.py --database data/ant1p1d0r.sqlite3 --output backups
```

Export cases for one server:

```powershell
python scripts/export_cases.py --guild-id 123456789012345678 --output exports/server-cases.json
```

Do not copy only the main database file while the application is running; WAL contents may still be active. Exports contain moderation evidence and should be handled as private server data.

## Secrets

- Keep `.env` outside version control.
- Use a unique random API token.
- Rotate the Discord bot token if it is exposed.
- Restrict filesystem access to the database and model files.
- Keep API binding on loopback unless a protected reverse proxy is configured.

## Monitoring

- `/health` checks API process liveness.
- `/ready` checks API and database readiness.
- Bot connection state is reported in process logs.
- Review logs for failed Discord actions and ONNX inference fallback messages.
- Monitor disk usage for SQLite growth and create regular backups.
- Keep model files versioned separately from this public source repository.
