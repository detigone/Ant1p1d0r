# Operations and deployment

## Discord application

Enable the privileged **Message Content Intent** in the Discord Developer Portal. The bot also enables it in its Gateway intents.

Grant only the permissions required by enabled features:

- View Channels
- Read Message History
- Send Messages (only if you later enable public responses)
- Manage Messages (only for high-confidence automatic deletion)
- Moderate Members (for staff-issued timeouts)

Do not grant Administrator.

## Safe rollout

1. Deploy with `MODERATION_MODE=review`.
2. Collect detections during representative server traffic.
3. Review cases and mark them confirmed or dismissed.
4. Tune per-guild thresholds and detector settings.
5. Enable automatic deletion only after false positives are understood.
6. Keep the bot in review mode for categories that are not reliably detected.

Automatic deletion requires all three conditions: `MODERATION_MODE=enforce`, guild policy `auto_delete=true`, and a high-confidence hard rule whose score reaches the configured delete threshold. Neural or lexical classification alone cannot trigger automatic deletion.

## Data

SQLite is stored at `DATABASE_PATH`. The database uses WAL mode. Bot and API processes can share the same database file when they run on the same host and filesystem.

Back up the database using SQLite's online backup API:

```powershell
python scripts/backup_db.py --database data/ant1p1d0r.sqlite3 --output backups
```

Do not copy only the main database file while the application is running; WAL contents may still be active.

## Secrets

- Keep `.env` outside version control.
- Use a unique random API token.
- Rotate the Discord bot token if it is exposed.
- Restrict filesystem access to the database and model files.
- Keep API binding on loopback unless a protected reverse proxy is configured.

## Monitoring

- `/health` checks API process liveness.
- Bot connection state is reported in process logs.
- Review logs for failed Discord actions and ONNX inference fallback messages.
- Monitor disk usage for SQLite growth and create regular backups.
- Keep model files versioned separately from this public source repository.
