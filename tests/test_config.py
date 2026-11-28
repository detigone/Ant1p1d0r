import runpy
from pathlib import Path

from ant1p1d0r.settings import Settings

inspect_settings = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "scripts" / "check_config.py")
)["inspect_settings"]


def test_config_reports_missing_secrets_without_exposing_them(tmp_path):
    settings = Settings(
        discord_token="",
        api_token="change-me",
        database_path=tmp_path / "data" / "bot.sqlite3",
    )
    checks = inspect_settings(settings)
    by_name = {name: (passed, detail) for name, passed, detail in checks}
    assert by_name["Discord token"][0] is False
    assert by_name["API token"][0] is False
    assert "change-me" not in by_name["API token"][1]


def test_config_accepts_local_fallback_without_model(tmp_path):
    settings = Settings(
        discord_token="discord-secret",
        api_token="x" * 48,
        database_path=tmp_path / "bot.sqlite3",
    )
    checks = inspect_settings(settings)
    assert all(passed for _, passed, _ in checks)
