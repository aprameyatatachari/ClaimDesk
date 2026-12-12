"""Policy lookup data access."""

from __future__ import annotations

import sqlite3

from app.normalization import normalize_registration


def find_policy(
    connection: sqlite3.Connection, policy_no: str, registration: str
) -> sqlite3.Row | None:
    """Match policy number and registration together, ignoring registration separators."""

    return connection.execute(
        """
        SELECT * FROM policies
        WHERE UPPER(policy_no) = UPPER(?) AND reg_no_normalized = ?
        """,
        (policy_no.strip(), normalize_registration(registration)),
    ).fetchone()


def get_policy_by_number(connection: sqlite3.Connection, policy_no: str) -> sqlite3.Row | None:
    """Return a policy by its supplied number."""

    return connection.execute(
        "SELECT * FROM policies WHERE UPPER(policy_no) = UPPER(?)", (policy_no.strip(),)
    ).fetchone()


def get_policy(connection: sqlite3.Connection, policy_id: str) -> sqlite3.Row | None:
    """Return a policy by its primary key."""

    return connection.execute("SELECT * FROM policies WHERE policy_id = ?", (policy_id,)).fetchone()


def policy_summary(row: sqlite3.Row) -> dict:
    """Build the customer-safe policy summary shared by both apps."""

    return {
        "policy_no": row["policy_no"],
        "holder_first_name": row["holder_first_name"],
        "city": row["city"],
        "make_model": row["make_model"],
        "reg_no": row["reg_no"],
        "first_registration_date": row["first_registration_date"],
        "idv_inr": row["idv_inr"],
        "start_date": row["start_date"],
        "end_date": row["end_date"],
        "zero_dep_addon": bool(row["zero_dep_addon"]),
        "ncb_percent": row["ncb_percent"],
    }
