"""Ops routes: queue, claim detail, review updates and photo review."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Query, Response

from app.deps import Connection
from app.domain import CLAIM_TYPES, STATUSES
from app.errors import ValidationError
from app.features.claims import get_ops_claim, get_ops_queue, get_photo, update_claim
from app.schemas import ClaimUpdate, OpsClaimDetail, OpsQueueResponse

router = APIRouter(prefix="/ops", tags=["ops"])


@router.get("/claims")
def ops_queue(
    connection: Connection,
    q: str | None = Query(default=None, max_length=100),
    status: str | None = Query(default=None),
    claim_type: str | None = Query(default=None),
    sort: Literal["oldest", "newest"] = "oldest",
) -> OpsQueueResponse:
    """Return the claims queue, oldest first unless asked otherwise."""

    if status is not None and status not in STATUSES:
        raise ValidationError("Unknown status filter.")
    if claim_type is not None and claim_type not in CLAIM_TYPES:
        raise ValidationError("Unknown claim type filter.")
    return OpsQueueResponse(**get_ops_queue(connection, q, status, claim_type, sort))


@router.get("/claims/{claim_id}")
def ops_claim(claim_id: str, connection: Connection) -> OpsClaimDetail:
    """Return every recorded detail for one claim."""

    return OpsClaimDetail(**get_ops_claim(connection, claim_id))


@router.patch("/claims/{claim_id}")
def update_ops_claim(claim_id: str, payload: ClaimUpdate, connection: Connection) -> OpsClaimDetail:
    """Change status, next action, or add a public message and internal note."""

    return OpsClaimDetail(**update_claim(connection, claim_id, payload))


@router.get("/claims/{claim_id}/photos/{photo_id}")
def ops_photo(claim_id: str, photo_id: str, connection: Connection) -> Response:
    """Serve stored photo bytes to the reviewer."""

    photo = get_photo(connection, claim_id, photo_id, policy_id=None)
    return Response(
        content=photo["content"],
        media_type=photo["media_type"],
        headers={
            "Content-Disposition": "inline",
            "Cache-Control": "private, max-age=300",
            "X-Content-Type-Options": "nosniff",
        },
    )
