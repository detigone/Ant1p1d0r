from __future__ import annotations

import argparse
import json
from pathlib import Path

from ant1p1d0r.settings import get_settings
from ant1p1d0r.storage import CaseStore


def main() -> int:
    parser = argparse.ArgumentParser(description="Export moderation cases for one Discord server.")
    parser.add_argument("--guild-id", required=True, type=int)
    parser.add_argument("--limit", type=int, default=200)
    parser.add_argument("--output", type=Path, default=Path("exports/cases.json"))
    args = parser.parse_args()
    if args.guild_id <= 0:
        parser.error("--guild-id must be a positive Discord snowflake")

    store = CaseStore(get_settings().database_path)
    cases = store.list_cases(guild_id=args.guild_id, limit=max(1, min(args.limit, 200)))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_suffix(args.output.suffix + ".part")
    try:
        temporary.write_text(
            json.dumps(
                {"guild_id": args.guild_id, "exported_cases": len(cases), "items": cases},
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        temporary.replace(args.output)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    print(f"Exported {len(cases)} cases to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
