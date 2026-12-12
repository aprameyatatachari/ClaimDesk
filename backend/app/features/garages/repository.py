"""Garage data access."""

from __future__ import annotations

import sqlite3


def list_garages(connection: sqlite3.Connection) -> list[sqlite3.Row]:
    """Return every garage in display order."""

    return list(connection.execute("SELECT * FROM garages ORDER BY name"))


def get_garage(connection: sqlite3.Connection, garage_id: str) -> sqlite3.Row | None:
    """Return a garage by ID."""

    return connection.execute("SELECT * FROM garages WHERE garage_id = ?", (garage_id,)).fetchone()


def garage_summary(row: sqlite3.Row) -> dict:
    """Build the shared garage summary."""

    return {
        "garage_id": row["garage_id"],
        "name": row["name"],
        "city": row["city"],
        "network": bool(row["network"]),
    }
