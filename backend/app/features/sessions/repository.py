"""Short-lived customer sessions bound to one verified policy."""

from __future__ import annotations

import hashlib
import secrets
import sqlite3
from datetime import datetime, timedelta

SESSION_COOKIE_NAME = "claimdesk_session"


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(
    connection: sqlite3.Connection,
    policy_id: str,
    ttl_seconds: int,
    now: datetime,
) -> str:
    """Create a session row and return the opaque cookie token."""

    token = secrets.token_urlsafe(32)
    expires_at = (now + timedelta(seconds=ttl_seconds)).isoformat()
    connection.execute("DELETE FROM customer_sessions WHERE expires_at <= ?", (now.isoformat(),))
    connection.execute(
        """
        INSERT INTO customer_sessions (session_id, policy_id, created_at, expires_at)
        VALUES (?, ?, ?, ?)
        """,
        (_hash_token(token), policy_id, now.isoformat(), expires_at),
    )
    return token


def resolve_session(
    connection: sqlite3.Connection, token: str, now: datetime
) -> sqlite3.Row | None:
    """Return the unexpired session row for a cookie token."""

    return connection.execute(
        """
        SELECT * FROM customer_sessions
        WHERE session_id = ? AND expires_at > ?
        """,
        (_hash_token(token), now.isoformat()),
    ).fetchone()


def delete_session(connection: sqlite3.Connection, token: str) -> None:
    """Remove one session, used when the cookie is cleared."""

    connection.execute("DELETE FROM customer_sessions WHERE session_id = ?", (_hash_token(token),))
