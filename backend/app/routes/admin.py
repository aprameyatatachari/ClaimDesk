"""Admin routes. Reset is demo-only; the SLA job is part of the API contract."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Body, Request

from app.clock import now_naive
from app.deps import Connection
from app.errors import NotFoundError
from app.features.admin import reset_demo
from app.features.automation import run_sla
from app.schemas import ResetResponse, RunSlaRequest, RunSlaResponse, SlaActionOut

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


@router.post("/run-sla")
def run_sla_now(
    connection: Connection,
    payload: Annotated[RunSlaRequest | None, Body()] = None,
) -> RunSlaResponse:
    """Run the B5 SLA job for one instant and report the actions taken.

    Safe to call repeatedly: each call only acts on what has become due since
    the last run, so a scheduler can poll it as often as it likes.
    """

    requested: datetime = payload.now if payload is not None and payload.now else now_naive()
    if requested.tzinfo is not None:
        requested = requested.replace(tzinfo=None)
    actions = run_sla(connection, requested)
    return RunSlaResponse(actions=[SlaActionOut(**action) for action in actions])
