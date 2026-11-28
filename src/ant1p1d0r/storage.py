import json
import sqlite3
from pathlib import Path
from typing import Any

from .moderation.schemas import ModerationResult


class CaseStore:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS moderation_cases (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guild_id INTEGER NOT NULL,
                    channel_id INTEGER NOT NULL,
                    message_id INTEGER NOT NULL UNIQUE,
                    user_id INTEGER NOT NULL,
                    score REAL NOT NULL,
                    action TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            connection.execute("CREATE INDEX IF NOT EXISTS idx_cases_guild_created ON moderation_cases(guild_id, created_at)")

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def save(self, result: ModerationResult) -> None:
        payload = result.to_dict()
        with self._connect() as connection:
            connection.execute(
                """INSERT OR IGNORE INTO moderation_cases
                (guild_id, channel_id, message_id, user_id, score, action, payload, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (result.guild_id, result.channel_id, result.message_id, result.user_id,
                 result.score, result.action.value, json.dumps(payload, ensure_ascii=False),
                 result.created_at),
            )

    def list_cases(self, guild_id: int | None = None, limit: int = 50) -> list[dict[str, Any]]:
        query = "SELECT payload FROM moderation_cases"
        params: list[Any] = []
        if guild_id is not None:
            query += " WHERE guild_id = ?"
            params.append(guild_id)
        query += " ORDER BY id DESC LIMIT ?"
        params.append(max(1, min(limit, 200)))
        with self._connect() as connection:
            rows = connection.execute(query, params).fetchall()
        return [json.loads(row["payload"]) for row in rows]

    def stats(self, guild_id: int | None = None) -> dict[str, int]:
        query = "SELECT action, COUNT(*) AS count FROM moderation_cases"
        params: list[Any] = []
        if guild_id is not None:
            query += " WHERE guild_id = ?"
            params.append(guild_id)
        query += " GROUP BY action"
        with self._connect() as connection:
            rows = connection.execute(query, params).fetchall()
        return {row["action"]: row["count"] for row in rows}
