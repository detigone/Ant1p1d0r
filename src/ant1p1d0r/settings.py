from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", env_ignore_empty=True
    )

    discord_token: str = ""
    api_token: str = "change-me"
    database_path: Path = Path("data/ant1p1d0r.sqlite3")
    api_host: str = "127.0.0.1"
    api_port: int = 8080
    log_level: str = "INFO"
    moderation_mode: Literal["review", "enforce"] = "review"
    case_retention_days: int = Field(default=180, ge=1, le=3650)
    local_model_path: Path | None = None
    local_tokenizer_path: Path | None = None
    model_labels: str = "non-toxic,insult,obscenity,threat,dangerous"
    model_threshold: float = Field(default=0.72, ge=0.01, le=0.99)
    model_max_length: int = Field(default=256, ge=16, le=2048)
    model_output_mode: Literal["auto", "probabilities", "multiclass", "multilabel"] = "multilabel"


@lru_cache
def get_settings() -> Settings:
    return Settings()
