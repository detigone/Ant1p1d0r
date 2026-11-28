import json
import sqlite3
from pathlib import Path
from typing import Any

from .moderation.policy import ModerationPolicy
from .moderation.schemas import ModerationResult


class CaseStore:
    """SQLite persistence. Connections are short-lived and safe across bot/API threads."""

    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=15)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    def ping(self) -> bool:
        with self._connect() as db:
            return db.execute("SELECT 1").fetchone()[0] == 1

    def _initialize(self) -> None:
        with self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS moderation_cases (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
                    channel_id INTEGER NOT NULL, message_id INTEGER NOT NULL UNIQUE,
                    user_id INTEGER NOT NULL, score REAL NOT NULL, action TEXT NOT NULL,
                    payload TEXT NOT NULL, created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_cases_guild_created
                    ON moderation_cases(guild_id, created_at DESC);
                CREATE TABLE IF NOT EXISTS guild_settings (
                    guild_id INTEGER PRIMARY KEY, settings_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS warnings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL, moderator_id INTEGER NOT NULL,
                    reason TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS idx_warnings_member
                    ON warnings(guild_id, user_id, created_at DESC);
                CREATE TABLE IF NOT EXISTS action_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
                    actor_id INTEGER, target_id INTEGER, action TEXT NOT NULL,
                    reason TEXT NOT NULL, metadata_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX IF NOT EXISTS idx_action_log_guild_created
                    ON action_log(guild_id, created_at DESC);
                CREATE TABLE IF NOT EXISTS case_reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
                    message_id INTEGER NOT NULL, reviewer_id INTEGER NOT NULL,
                    decision TEXT NOT NULL CHECK(decision IN ('confirmed','dismissed')),
                    note TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(guild_id, message_id)
                );
            """)

    def save(self, result: ModerationResult) -> None:
        with self._connect() as db:
            db.execute(
                """INSERT OR IGNORE INTO moderation_cases
                (guild_id,channel_id,message_id,user_id,score,action,payload,created_at)
                VALUES (?,?,?,?,?,?,?,?)""",
                (result.guild_id, result.channel_id, result.message_id, result.user_id,
                 result.score, result.action.value,
                 json.dumps(result.to_dict(), ensure_ascii=False), result.created_at),
            )

    def list_cases(self, guild_id: int | None = None, limit: int = 50) -> list[dict[str, Any]]:
        query = """
            SELECT c.payload, r.reviewer_id, r.decision, r.note, r.created_at AS reviewed_at
            FROM moderation_cases AS c
            LEFT JOIN case_reviews AS r
              ON r.guild_id = c.guild_id AND r.message_id = c.message_id
        """
        params: list[Any] = []
        if guild_id is not None:
            query += " WHERE c.guild_id = ?"
            params.append(guild_id)
        query += " ORDER BY c.id DESC LIMIT ?"
        params.append(max(1, min(limit, 200)))
        with self._connect() as db:
            rows = db.execute(query, params).fetchall()
        items = []
        for row in rows:
            item = json.loads(row["payload"])
            item["review"] = (
                {"reviewer_id": row["reviewer_id"], "decision": row["decision"],
                 "note": row["note"], "created_at": row["reviewed_at"]}
                if row["decision"] else None
            )
            items.append(item)
        return items

    def get_case(self, message_id: int, guild_id: int) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute(
                "SELECT payload FROM moderation_cases WHERE message_id=? AND guild_id=?",
                (message_id, guild_id),
            ).fetchone()
        return json.loads(row["payload"]) if row else None

    def review_case(self, guild_id: int, message_id: int, reviewer_id: int,
                    decision: str, note: str = "") -> dict[str, Any]:
        if decision not in {"confirmed", "dismissed"}:
            raise ValueError("Unsupported case review decision")
        if self.get_case(message_id, guild_id) is None:
            raise LookupError("Moderation case does not exist")
        with self._connect() as db:
            db.execute(
                """INSERT INTO case_reviews(guild_id,message_id,reviewer_id,decision,note)
                VALUES(?,?,?,?,?)
                ON CONFLICT(guild_id,message_id) DO UPDATE SET
                    reviewer_id=excluded.reviewer_id, decision=excluded.decision,
                    note=excluded.note, created_at=CURRENT_TIMESTAMP""",
                (guild_id, message_id, reviewer_id, decision, note[:500]),
            )
        return self.get_case_review(guild_id, message_id) or {}

    def get_case_review(self, guild_id: int, message_id: int) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute(
                """SELECT reviewer_id,decision,note,created_at FROM case_reviews
                WHERE guild_id=? AND message_id=?""", (guild_id, message_id)
            ).fetchone()
        return dict(row) if row else None

    def stats(self, guild_id: int | None = None) -> dict[str, int]:
        query, params = "SELECT action, COUNT(*) AS count FROM moderation_cases", []
        if guild_id is not None:
            query += " WHERE guild_id = ?"
            params.append(guild_id)
        query += " GROUP BY action"
        with self._connect() as db:
            rows = db.execute(query, params).fetchall()
        return {row["action"]: row["count"] for row in rows}

    def review_stats(self, guild_id: int | None = None) -> dict[str, int]:
        query, params = "SELECT decision, COUNT(*) AS count FROM case_reviews", []
        if guild_id is not None:
            query += " WHERE guild_id = ?"
            params.append(guild_id)
        query += " GROUP BY decision"
        with self._connect() as db:
            rows = db.execute(query, params).fetchall()
        return {row["decision"]: row["count"] for row in rows}

    def get_policy(self, guild_id: int) -> ModerationPolicy:
        with self._connect() as db:
            row = db.execute("SELECT settings_json FROM guild_settings WHERE guild_id=?",
                             (guild_id,)).fetchone()
        if not row:
            return ModerationPolicy()
        raw = json.loads(row["settings_json"])
        allowed = ModerationPolicy.__dataclass_fields__
        values = {key: value for key, value in raw.items() if key in allowed}
        for key in ("blocked_domains", "allowed_domains", "ignored_channels", "trusted_roles"):
            if key in values:
                values[key] = tuple(values[key])
        return ModerationPolicy(**values)

    def set_policy(self, guild_id: int, policy: ModerationPolicy) -> None:
        from dataclasses import asdict
        with self._connect() as db:
            db.execute(
                """INSERT INTO guild_settings(guild_id,settings_json,updated_at)
                VALUES (?,?,CURRENT_TIMESTAMP)
                ON CONFLICT(guild_id) DO UPDATE SET
                settings_json=excluded.settings_json,updated_at=CURRENT_TIMESTAMP""",
                (guild_id, json.dumps(asdict(policy))),
            )

    def add_warning(self, guild_id: int, user_id: int, moderator_id: int, reason: str) -> int:
        with self._connect() as db:
            cursor = db.execute(
                "INSERT INTO warnings(guild_id,user_id,moderator_id,reason) VALUES(?,?,?,?)",
                (guild_id, user_id, moderator_id, reason[:500]),
            )
            return int(cursor.lastrowid)

    def warning_count(self, guild_id: int, user_id: int) -> int:
        with self._connect() as db:
            row = db.execute(
                "SELECT COUNT(*) AS total FROM warnings WHERE guild_id=? AND user_id=?",
                (guild_id, user_id),
            ).fetchone()
        return int(row["total"])

    def list_warnings(self, guild_id: int, user_id: int, limit: int = 10) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute(
                """SELECT id,moderator_id,reason,created_at FROM warnings
                WHERE guild_id=? AND user_id=? ORDER BY id DESC LIMIT ?""",
                (guild_id, user_id, max(1, min(limit, 50))),
            ).fetchall()
        return [dict(row) for row in rows]

    def list_actions(self, guild_id: int, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute(
                """SELECT id,actor_id,target_id,action,reason,metadata_json,created_at
                FROM action_log WHERE guild_id=? ORDER BY id DESC LIMIT ?""",
                (guild_id, max(1, min(limit, 200))),
            ).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            item["metadata"] = json.loads(item.pop("metadata_json"))
            items.append(item)
        return items

    def prune_before(self, cutoff_iso: str) -> dict[str, int]:
        """Delete moderation records older than a timezone-aware ISO-8601 cutoff."""
        with self._connect() as db:
            case_reviews = db.execute(
                """DELETE FROM case_reviews WHERE EXISTS (
                    SELECT 1 FROM moderation_cases AS c
                    WHERE c.guild_id=case_reviews.guild_id
                      AND c.message_id=case_reviews.message_id
                      AND datetime(c.created_at) < datetime(?)
                )""", (cutoff_iso,)
            ).rowcount
            cases = db.execute(
                "DELETE FROM moderation_cases WHERE datetime(created_at) < datetime(?)",
                (cutoff_iso,),
            ).rowcount
            warnings = db.execute(
                "DELETE FROM warnings WHERE datetime(created_at) < datetime(?)", (cutoff_iso,)
            ).rowcount
            actions = db.execute(
                "DELETE FROM action_log WHERE datetime(created_at) < datetime(?)", (cutoff_iso,)
            ).rowcount
        return {"cases": cases, "reviews": case_reviews, "warnings": warnings, "actions": actions}

    def log_action(self, guild_id: int, actor_id: int | None, target_id: int | None,
                   action: str, reason: str, metadata: dict[str, Any] | None = None) -> None:
        with self._connect() as db:
            db.execute(
                """INSERT INTO action_log(guild_id,actor_id,target_id,action,reason,metadata_json)
                VALUES(?,?,?,?,?,?)""",
                (guild_id, actor_id, target_id, action, reason[:500],
                 json.dumps(metadata or {}, ensure_ascii=False)),
            )
