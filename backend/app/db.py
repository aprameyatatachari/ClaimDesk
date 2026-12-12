"""SQLite connections, migrations, initialization and transactions."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from app.config import Settings

MIGRATIONS_DIR = Path(__file__).resolve().parents[1] / "db" / "migrations"


def connect(db_path: Path) -> sqlite3.Connection:
    """Open a connection with the pragmas this app depends on."""

    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path, isolation_level=None, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute("PRAGMA busy_timeout = 5000")
    connection.execute("PRAGMA synchronous = NORMAL")
    return connection


@contextmanager
def transaction(connection: sqlite3.Connection) -> Iterator[None]:
    """Run a write transaction, rolling back completely on error."""

    connection.execute("BEGIN IMMEDIATE")
    try:
        yield
    except Exception:
        connection.rollback()
        raise
    else:
        connection.commit()


def apply_migrations(connection: sqlite3.Connection) -> None:
    """Apply every migration file that has not run yet, in numeric order."""

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL
        )
        """
    )
    applied = {
        row["version"] for row in connection.execute("SELECT version FROM schema_migrations")
    }
    for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
        version = int(path.stem.split("_", 1)[0])
        if version in applied:
            continue
        connection.executescript(path.read_text(encoding="utf-8"))
        connection.execute(
            "INSERT INTO schema_migrations (version, applied_at) VALUES (?, datetime('now'))",
            (version,),
        )


def initialize_database(settings: Settings) -> None:
    """Create the schema and import the seed once for an empty database."""

    connection = connect(settings.db_path)
    try:
        apply_migrations(connection)
        policy_count = connection.execute("SELECT COUNT(*) FROM policies").fetchone()[0]
        if policy_count == 0:
            from app.seed import import_seed

            with transaction(connection):
                import_seed(connection, settings.data_dir)
    finally:
        connection.close()
