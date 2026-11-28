import runpy
import sqlite3
from pathlib import Path

main = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "scripts" / "backup_db.py")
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
    assert main() == 0
    backups = list((tmp_path / "backups").glob("*.sqlite3"))
    assert len(backups) == 1
    with sqlite3.connect(backups[0]) as connection:
        assert connection.execute("SELECT value FROM sample").fetchone()[0] == "persisted"
