"""Customer-facing routes: policy verification, filing, tracking and photos."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, File, Form, Request, Response, UploadFile, status

from app.clock import now_naive
from app.config import Settings
from app.db import transaction
from app.deps import Connection, OptionalSession, RequiredSession, SessionToken
from app.errors import (
    NotFoundError,
    UnauthorizedError,
    UploadTooLargeError,
)
from app.features.claims import (
    PendingPhoto,
    add_document,
    add_photos,
    create_claim,
    get_customer_claim,
    get_document,
    get_photo,
    get_public_status,
    list_customer_claims,
    record_decision,
)
from app.features.claims.photo_validation import size_limit_text
from app.features.garages import garage_summary, list_garages
from app.features.policies import (
    find_policy,
    get_policy,
    get_policy_by_number,
    policy_summary,
)
from app.features.sessions import (
    SESSION_COOKIE_NAME,
    create_session,
    delete_session,
)
from app.schemas import (
    ClaimCreate,
    ClaimStatusResponse,
    CustomerClaimDetail,
    CustomerClaimSummary,
    CustomerDecisionRequest,
    DocumentUploadResponse,
    FiledClaimResponse,
    GarageSummary,
    PhotoUploadResponse,
    PolicyLookupRequest,
    PolicySummary,
)

router = APIRouter(tags=["customer"])


@router.post("/customer/policy-lookup")
def policy_lookup(
    payload: PolicyLookupRequest,
    response: Response,
    request: Request,
    connection: Connection,
) -> dict[str, PolicySummary]:
    """Verify a policy number and registration, then start a scoped session."""

    settings: Settings = request.app.state.settings
    policy = find_policy(connection, payload.policy_no, payload.registration)
    if policy is None:
        raise NotFoundError("We could not match that policy and registration.")
    with transaction(connection):
        token = create_session(
            connection, policy["policy_id"], settings.session_ttl_seconds, now_naive()
        )
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=settings.session_ttl_seconds,
        httponly=True,
        samesite="lax",
        path="/",
    )
    return {"policy": PolicySummary(**policy_summary(policy))}


@router.get("/customer/session")
def read_session(connection: Connection, session: RequiredSession) -> dict[str, PolicySummary]:
    """Restore the verified policy after a page reload."""

    policy = get_policy(connection, session["policy_id"])
    if policy is None:
        raise UnauthorizedError("Your session is no longer valid.")
    return {"policy": PolicySummary(**policy_summary(policy))}


@router.post("/customer/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    connection: Connection,
    session_token: SessionToken = None,
) -> Response:
    """Clear the session cookie and its server-side row."""

    if session_token:
        with transaction(connection):
            delete_session(connection, session_token)
    response.delete_cookie(SESSION_COOKIE_NAME, path="/")
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/garages")
def garages(connection: Connection) -> list[GarageSummary]:
    """List garages with the network flag used for the cashless hint."""

    return [GarageSummary(**garage_summary(row)) for row in list_garages(connection)]


@router.post("/claims", status_code=status.HTTP_201_CREATED)
def file_claim(
    payload: ClaimCreate,
    connection: Connection,
    session: OptionalSession,
) -> FiledClaimResponse:
    """File a claim, scoped to the session policy when one exists."""

    session_policy = get_policy(connection, session["policy_id"]) if session else None
    if payload.policy_no and session_policy is None:
        # The official contract posts a complete claim without a cookie.
        if get_policy_by_number(connection, payload.policy_no) is None:
            raise NotFoundError("Policy not found.")
    return FiledClaimResponse(**create_claim(connection, payload, session_policy))


@router.get("/claims/{claim_id}/status")
def public_claim_status(claim_id: str, connection: Connection) -> ClaimStatusResponse:
    """Return public status by claim reference, with no personal data."""

    return ClaimStatusResponse(**get_public_status(connection, claim_id))


@router.get("/customer/claims")
def customer_claims(connection: Connection, session: RequiredSession) -> list[CustomerClaimSummary]:
    """List claims under the verified policy, newest first."""

    return [
        CustomerClaimSummary(**claim)
        for claim in list_customer_claims(connection, session["policy_id"])
    ]


@router.get("/customer/claims/{claim_id}")
def customer_claim(
    claim_id: str, connection: Connection, session: RequiredSession
) -> CustomerClaimDetail:
    """Return one claim under the verified policy."""

    return CustomerClaimDetail(**get_customer_claim(connection, claim_id, session["policy_id"]))


@router.post(
    "/customer/claims/{claim_id}/photos",
    status_code=status.HTTP_201_CREATED,
)
async def upload_photos(
    claim_id: str,
    request: Request,
    connection: Connection,
    session: RequiredSession,
    files: Annotated[list[UploadFile], File()],
) -> PhotoUploadResponse:
    """Upload damage photos for a claim under the verified policy."""

    settings: Settings = request.app.state.settings
    pending: list[PendingPhoto] = []
    for upload in files:
        if upload.size is not None and upload.size > settings.max_upload_bytes:
            raise UploadTooLargeError(
                f"Each photo must be {size_limit_text(settings.max_upload_bytes)} or smaller."
            )
        content = await upload.read(settings.max_upload_bytes + 1)
        pending.append(PendingPhoto(filename=upload.filename or "", content=content))
    result = add_photos(connection, claim_id, session["policy_id"], pending, settings)
    return PhotoUploadResponse(**result)


@router.get("/customer/claims/{claim_id}/photos/{photo_id}")
def customer_photo(
    claim_id: str,
    photo_id: str,
    connection: Connection,
    session: RequiredSession,
) -> Response:
    """Serve stored photo bytes for a claim under the verified policy."""

    photo = get_photo(connection, claim_id, photo_id, session["policy_id"])
    return Response(
        content=photo["content"],
        media_type=photo["media_type"],
        headers={
            "Content-Disposition": "inline",
            "Cache-Control": "private, max-age=300",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post(
    "/customer/claims/{claim_id}/documents",
    status_code=status.HTTP_201_CREATED,
)
def upload_document(
    claim_id: str,
    request: Request,
    connection: Connection,
    session: RequiredSession,
    document_type: Annotated[str, Form()],
    file: Annotated[UploadFile, File()],
) -> DocumentUploadResponse:
    """Upload one required document for a claim under the verified policy."""

    settings: Settings = request.app.state.settings
    content = file.file.read(settings.max_upload_bytes + 1)
    result = add_document(
        connection,
        claim_id,
        session["policy_id"],
        document_type.strip().upper(),
        PendingPhoto(filename=file.filename or "", content=content),
        settings,
    )
    return DocumentUploadResponse(**result)


@router.get("/customer/claims/{claim_id}/documents/{file_id}")
def customer_document(
    claim_id: str,
    file_id: str,
    connection: Connection,
    session: RequiredSession,
) -> Response:
    """Serve stored document bytes for a claim under the verified policy."""

    document = get_document(connection, claim_id, file_id, session["policy_id"])
    return Response(
        content=document["content"],
        media_type=document["media_type"],
        headers={
            "Content-Disposition": f'inline; filename="{document["filename"]}"',
            "Cache-Control": "private, max-age=300",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post("/customer/claims/{claim_id}/decision")
def decide_claim(
    claim_id: str,
    payload: CustomerDecisionRequest,
    connection: Connection,
    session: RequiredSession,
) -> CustomerClaimDetail:
    """Record the customer's answer to the no-claim-bonus advisory."""

    return CustomerClaimDetail(
        **record_decision(connection, claim_id, session["policy_id"], payload.decision)
    )
