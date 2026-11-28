from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path

from ant1p1d0r.settings import Settings, get_settings


def inspect_settings(settings: Settings) -> list[tuple[str, bool, str]]:
    checks = [
        ("Discord token", bool(settings.discord_token),
         "configured" if settings.discord_token else "DISCORD_TOKEN is empty"),
        ("API token", settings.api_token not in {"", "change-me"} and len(settings.api_token) >= 32,
         "configured" if len(settings.api_token) >= 32 and settings.api_token != "change-me"
         else "replace API_TOKEN with a random value of at least 32 characters"),
        ("Moderation mode", settings.moderation_mode in {"review", "enforce"},
         settings.moderation_mode),
        ("Retention", 1 <= settings.case_retention_days <= 3650,
         f"{settings.case_retention_days} days"),
    ]

    model_requested = bool(settings.local_model_path or settings.local_tokenizer_path)
    if model_requested:
        model_ok = bool(
            settings.local_model_path and settings.local_model_path.is_file()
            and settings.local_tokenizer_path and settings.local_tokenizer_path.is_file()
        )
        checks.append((
            "Local model files", model_ok,
            "both model and tokenizer found" if model_ok
            else "download model and tokenizer or clear both LOCAL_MODEL_PATH and LOCAL_TOKENIZER_PATH",
        ))
        runtime_ok = all(importlib.util.find_spec(name) for name in ("numpy", "onnxruntime", "tokenizers"))
        checks.append((
            "Local model runtime", runtime_ok,
            "runtime dependencies available" if runtime_ok
            else 'install with: python -m pip install -e ".[local-model]"',
        ))
    else:
        checks.append(("Local model", True, "not configured; deterministic fallback will run"))

    checks.append((
        "Database directory", settings.database_path.parent.exists()
        or settings.database_path.parent.parent.exists(),
        str(settings.database_path.parent),
    ))
    return checks


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Ant1p1d0r runtime configuration.")
    parser.add_argument("--strict", action="store_true",
                        help="return a non-zero exit code for any failed check")
    args = parser.parse_args()

    checks = inspect_settings(get_settings())
    for name, passed, detail in checks:
        print(f"[{'OK' if passed else 'FAIL'}] {name}: {detail}")
    failed = sum(not passed for _, passed, _ in checks)
    print(f"Configuration checks: {len(checks) - failed} passed, {failed} failed")
    return 1 if args.strict and failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
