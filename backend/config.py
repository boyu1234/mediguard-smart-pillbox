"""Application configuration loaded from environment variables (no hardcoded secrets)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    env: str
    db_path: Path
    secret_key: str
    log_file: Path
    token_ttl_seconds: int


def get_settings() -> Settings:
    db_raw = os.getenv("MEDIGUARD_DB_PATH", "data/mediguard.db")
    log_raw = os.getenv("MEDIGUARD_LOG_FILE", "logs/mediguard.log")

    db_path = Path(db_raw)
    if not db_path.is_absolute():
        db_path = PROJECT_ROOT / db_path

    log_file = Path(log_raw)
    if not log_file.is_absolute():
        log_file = PROJECT_ROOT / log_file

    secret_key = os.getenv("MEDIGUARD_SECRET_KEY", "dev-only-insecure-secret-change-in-env")
    ttl = int(os.getenv("MEDIGUARD_TOKEN_TTL_SECONDS", "86400"))

    return Settings(
        env=os.getenv("MEDIGUARD_ENV", "development"),
        db_path=db_path,
        secret_key=secret_key,
        log_file=log_file,
        token_ttl_seconds=ttl,
    )
