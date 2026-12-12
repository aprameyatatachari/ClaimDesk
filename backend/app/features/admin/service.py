"""Admin operations for the local demo."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from app.seed import reset_database


def reset_demo(connection: sqlite3.Connection, data_dir: Path) -> None:
    """Restore the database to the supplied seed in one transaction."""

    reset_database(connection, data_dir)
