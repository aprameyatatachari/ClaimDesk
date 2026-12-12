"""Shared FastAPI dependencies."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from typing import Annotated

from fastapi import Cookie, Depends, Request

from app.clock import now_naive
from app.db import connect
from app.errors import UnauthorizedError
from app.features.sessions import SESSION_COOKIE_NAME, resolve_session


def get_connection(request: Request) -> Iterator[sqlite3.Connection]:
    """Open one short-lived SQLite connection per request."""

    connection = connect(request.app.state.settings.db_path)
    try:
        yield connection
    finally:
        connection.close()


Connection = Annotated[sqlite3.Connection, Depends(get_connection)]
SessionToken = Annotated[str | None, Cookie(alias=SESSION_COOKIE_NAME)]


def get_optional_session(
    connection: Connection, session_token: SessionToken = None
) -> sqlite3.Row | None:
    """Resolve a customer session when the cookie is present and valid."""

    if not session_token:
        return None
    return resolve_session(connection, session_token, now_naive())


OptionalSession = Annotated[sqlite3.Row | None, Depends(get_optional_session)]


def require_session(connection: Connection, session_token: SessionToken = None) -> sqlite3.Row:
    """Require a valid customer session for a scoped route."""

    if not session_token:
        raise UnauthorizedError("Verify your policy to continue.")
    session = resolve_session(connection, session_token, now_naive())
    if session is None:
        raise UnauthorizedError("Your session has expired. Verify your policy again.")
    return session


RequiredSession = Annotated[sqlite3.Row, Depends(require_session)]
