import json
import runpy
import sqlite3
from pathlib import Path

from ant1p1d0r.moderation.schemas import Action, ModerationResult
from ant1p1d0r.storage import CaseStore

backup_main = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "scripts" / "backup_db.py")
)["main"]
export_main = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "scripts" / "export_cases.py")
)["main"]


def test_backup_script_creates_valid_snapshot(tmp_path, monkeypatch):
    database = tmp_path / "source.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE sample(value TEXT)")
        connection.execute("INSERT INTO sample(value) VALUES ('persisted')")

    monkeypatch.setattr(
        "sys.argv",
        ["backup_db.py", "--database", str(database), "--output", str(tmp_path / "backups")],
    )
    assert backup_main() == 0
    backups = list((tmp_path / "backups").glob("*.sqlite3"))
    assert len(backups) == 1
    with sqlite3.connect(backups[0]) as connection:
        assert connection.execute("SELECT value FROM sample").fetchone()[0] == "persisted"


def test_export_script_exports_only_requested_guild(monkeypatch, tmp_path):
    database = tmp_path / "export.sqlite3"
    store = CaseStore(database)
    for guild_id, message_id in ((10, 100), (20, 200)):
        store.save(ModerationResult(
            guild_id=guild_id, channel_id=2, message_id=message_id, user_id=3,
            content_excerpt="case", score=0.6, action=Action.REVIEW,
        ))

    monkeypatch.setenv("DATABASE_PATH", str(database))
    from ant1p1d0r.settings import get_settings
    get_settings.cache_clear()
    output = tmp_path / "out" / "guild.json"
    monkeypatch.setattr(
        "sys.argv",
        ["export_cases.py", "--guild-id", "10", "--output", str(output)],
    )
    assert export_main() == 0
    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["guild_id"] == 10
    assert [item["guild_id"] for item in payload["items"]] == [10]
    get_settings.cache_clear()
