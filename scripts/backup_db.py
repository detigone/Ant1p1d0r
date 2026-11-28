from __future__ import annotations

import argparse
import sqlite3
from datetime import UTC, datetime
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a consistent SQLite online backup.")
    parser.add_argument("--database", type=Path, default=Path("data/ant1p1d0r.sqlite3"))
    parser.add_argument("--output", type=Path, default=Path("backups"))
    args = parser.parse_args()

    if not args.database.is_file():
        parser.error(f"Database file does not exist: {args.database}")

    args.output.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    destination = args.output / f"ant1p1d0r-{timestamp}.sqlite3"

    with sqlite3.connect(args.database) as source:
        with sqlite3.connect(destination) as target:
            source.backup(target)
            result = target.execute("PRAGMA integrity_check").fetchone()
            if not result or result[0] != "ok":
                destination.unlink(missing_ok=True)
                raise RuntimeError(f"Backup integrity check failed: {result}")

    print(f"Backup created: {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
