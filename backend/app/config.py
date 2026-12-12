"""Runtime configuration for the ClaimDesk backend.

All environment access lives here so the rest of the app receives typed settings.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = REPO_ROOT / "data"
DEFAULT_DB_PATH = REPO_ROOT / "backend" / "var" / "claimdesk.db"

DEMO_TODAY = "2026-12-12"


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, got {raw!r}") from exc


def _env_path(name: str, default: Path) -> Path:
    raw = os.getenv(name)
    if raw is None:
        return default
    path = Path(raw).expanduser()
    return path if path.is_absolute() else (REPO_ROOT / path).resolve()


@dataclass(frozen=True)
class Settings:
    """Typed application settings."""

    db_path: Path
    data_dir: Path
    demo_mode: bool
    demo_today: str
    session_ttl_minutes: int
    max_upload_bytes: int
    max_photos_per_claim: int
    max_files_per_upload: int

    @property
    def session_ttl_seconds(self) -> int:
        return self.session_ttl_minutes * 60


@lru_cache
def get_settings() -> Settings:
    """Return settings read from the environment, cached for the process."""

    return Settings(
        db_path=_env_path("DB_PATH", DEFAULT_DB_PATH),
        data_dir=_env_path("DATA_DIR", DEFAULT_DATA_DIR),
        demo_mode=_env_bool("DEMO_MODE", True),
        demo_today=os.getenv("DEMO_TODAY", DEMO_TODAY),
        session_ttl_minutes=_env_int("SESSION_TTL_MINUTES", 240),
        max_upload_bytes=_env_int("MAX_UPLOAD_BYTES", 5 * 1024 * 1024),
        max_photos_per_claim=_env_int("MAX_PHOTOS_PER_CLAIM", 10),
        max_files_per_upload=_env_int("MAX_FILES_PER_UPLOAD", 5),
    )
