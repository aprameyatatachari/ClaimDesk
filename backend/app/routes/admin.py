"""Admin routes. Available only when the app runs in demo mode."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Body, Request

from app.deps import Connection
from app.errors import NotFoundError
from app.features.admin import reset_demo
from app.schemas import ResetResponse

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/reset")
def reset(
    request: Request,
    connection: Connection,
    payload: Annotated[dict[str, Any] | None, Body()] = None,
) -> ResetResponse:
    """Restore the seed data. Only enabled for the local demo."""

    if not request.app.state.settings.demo_mode:
        raise NotFoundError("Not found.")
    reset_demo(connection, request.app.state.settings.data_dir)
    return ResetResponse(ok=True)
