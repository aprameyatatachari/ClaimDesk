"""Claim filing, tracking, upload and review business logic."""

from __future__ import annotations

import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime

from app.clock import now_naive
from app.config import Settings
from app.db import transaction
from app.domain import (
    CLAIM_FILED_PUBLIC_MESSAGE,
    STATUS_PUBLIC_MESSAGES,
    UPLOAD_RECEIVED_PUBLIC_MESSAGE,
)
from app.errors import ConflictError, NotFoundError, UploadTooLargeError, ValidationError
from app.features.claims import repository
from app.features.claims.photo_validation import (
    PhotoValidationError,
    safe_filename,
    size_limit_text,
    validate_image,
)
from app.features.claims.serializers import (
    claim_status,
    claim_summary,
    customer_detail,
    ops_detail,
    ops_queue_row,
    serialize_documents,
    serialize_estimate,
    serialize_events,
    serialize_photos,
    serialize_public_events,
)
from app.features.garages import garage_summary, get_garage
from app.features.policies import get_policy_by_number
from app.schemas import ClaimCreate, ClaimUpdate

CUSTOMER_PHOTO_PREFIX = "/api/customer/claims"
OPS_PHOTO_PREFIX = "/api/ops/claims"


@dataclass(frozen=True)
class PendingPhoto:
    """One uploaded file already read into memory."""

    filename: str
    content: bytes


def _clean_timestamp(value: datetime | None) -> str:
    if value is None:
        return now_naive().isoformat()
    return value.replace(tzinfo=None, microsecond=0).isoformat()


def _resolve_policy(
    connection: sqlite3.Connection,
    payload: ClaimCreate,
    session_policy: sqlite3.Row | None,
) -> sqlite3.Row:
    if session_policy is not None:
        if payload.policy_no and payload.policy_no.strip().upper() != session_policy["policy_no"]:
            raise ConflictError("The claim must use the policy verified in this session.")
        return session_policy

    if not payload.policy_no:
        raise ValidationError("policy_no is required when there is no customer session.")
    policy = get_policy_by_number(connection, payload.policy_no)
    if policy is None:
        raise NotFoundError("Policy not found.")
    return policy


def create_claim(
    connection: sqlite3.Connection,
    payload: ClaimCreate,
    session_policy: sqlite3.Row | None,
    now: datetime | None = None,
) -> dict:
    """File a claim in MANUAL_REVIEW and record its first public event."""

    policy = _resolve_policy(connection, payload, session_policy)
    # A stolen vehicle has no repairing garage, even if a caller sends one.
    garage_id = None if payload.claim_type == "theft" else payload.garage_id
    garage = get_garage(connection, garage_id) if garage_id else None
    if garage_id and garage is None:
        raise NotFoundError("Garage not found.")

    timestamp = _clean_timestamp(now)
    reported_at = _clean_timestamp(payload.reported_at) if payload.reported_at else timestamp
    documents = [doc for doc in dict.fromkeys(payload.documents_submitted) if doc != "PHOTOS"]
    next_owner = "customer"
    next_type = "upload_photos"
    next_text = (
        "Add CCTV, dashcam or phone screenshots of the theft so the reviewer can assess your claim."
        if payload.claim_type == "theft"
        else "Add photos of the damage so the reviewer can assess your claim."
    )

    with transaction(connection):
        claim_id = payload.claim_id or repository.allocate_claim_id(connection)
        if repository.claim_exists(connection, claim_id):
            raise ConflictError(f"Claim {claim_id} already exists.")

        connection.execute(
            """
            INSERT INTO claims (
                claim_id, policy_id, garage_id, claim_type, incident_date, reported_at,
                description, status, status_updated_at, next_action_owner, next_action_type,
                next_action_text, driver_had_valid_licence, alcohol_involved, commercial_use,
                incident_cause, reminders_sent, last_reminder_at, approved_amount_inr,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'MANUAL_REVIEW', ?, ?, ?, ?, ?, ?, ?, ?, 0, NULL,
                      NULL, ?, ?)
            """,
            (
                claim_id,
                policy["policy_id"],
                garage_id,
                payload.claim_type,
                payload.incident_date.isoformat(),
                reported_at,
                payload.description,
                timestamp,
                next_owner,
                next_type,
                next_text,
                int(payload.declarations.driver_had_valid_licence),
                int(payload.declarations.alcohol_involved),
                int(payload.declarations.commercial_use),
                payload.declarations.cause,
                timestamp,
                timestamp,
            ),
        )
        for document_type in documents:
            connection.execute(
                """
                INSERT INTO claim_documents (claim_id, document_type, source)
                VALUES (?, ?, 'declared')
                """,
                (claim_id, document_type),
            )
        for line_no, line in enumerate(payload.estimate, start=1):
            connection.execute(
                """
                INSERT INTO estimate_lines (claim_id, line_no, item, part_type, amount_paise)
                VALUES (?, ?, ?, ?, ?)
                """,
                (claim_id, line_no, line.item, line.part_type, line.amount_inr * 100),
            )
        repository.insert_event(
            connection,
            claim_id,
            timestamp,
            "customer",
            "CLAIM_FILED",
            to_status="MANUAL_REVIEW",
            public_message=f"{CLAIM_FILED_PUBLIC_MESSAGE} Reference {claim_id}.",
        )

    row = repository.get_claim_row(connection, claim_id)
    if row is None:  # pragma: no cover - impossible after a committed insert
        raise NotFoundError("Claim not found after creation.")
    return {
        "claim_id": row["claim_id"],
        "status": row["status"],
        "status_label": claim_summary(row)["status_label"],
        "next_action": {
            "owner": row["next_action_owner"],
            "type": row["next_action_type"],
            "text": row["next_action_text"],
        },
        "policy_no": policy["policy_no"],
        "garage": garage_summary(garage) if garage is not None else None,
        "created_at": row["created_at"],
    }


def list_customer_claims(connection: sqlite3.Connection, policy_id: str) -> list[dict]:
    """Return the verified policy's claims, newest first."""

    return [claim_summary(row) for row in repository.list_customer_claims(connection, policy_id)]


def _detail_parts(
    connection: sqlite3.Connection, row: sqlite3.Row, include_internal: bool, prefix: str
) -> tuple[list[dict], list[dict], list[dict], list[dict]]:
    documents = serialize_documents(
        row["claim_type"], repository.list_documents(connection, row["claim_id"])
    )
    estimate = serialize_estimate(repository.list_estimate_lines(connection, row["claim_id"]))
    photos = serialize_photos(
        repository.list_photos(connection, row["claim_id"]), row["claim_id"], prefix
    )
    events = serialize_events(
        repository.list_events(connection, row["claim_id"], include_internal),
        include_internal,
    )
    return documents, estimate, photos, events


def get_customer_claim(connection: sqlite3.Connection, claim_id: str, policy_id: str) -> dict:
    """Return one claim only when it belongs to the verified policy."""

    row = repository.get_claim_row(connection, claim_id)
    if row is None or row["policy_id"] != policy_id:
        raise NotFoundError("Claim not found.")
    parts = _detail_parts(connection, row, include_internal=False, prefix=CUSTOMER_PHOTO_PREFIX)
    return customer_detail(row, *parts)


def get_public_status(connection: sqlite3.Connection, claim_id: str) -> dict:
    """Return the claim's public status by reference, without personal data."""

    row = repository.get_claim_row(connection, claim_id)
    if row is None:
        raise NotFoundError("Claim not found.")
    events = repository.list_events(connection, claim_id, include_internal=False)
    return claim_status(row, serialize_public_events(events))


def get_ops_claim(connection: sqlite3.Connection, claim_id: str) -> dict:
    """Return the full reviewer record, including internal notes."""

    row = repository.get_claim_row(connection, claim_id)
    if row is None:
        raise NotFoundError("Claim not found.")
    parts = _detail_parts(connection, row, include_internal=True, prefix=OPS_PHOTO_PREFIX)
    return ops_detail(row, *parts)


def get_ops_queue(
    connection: sqlite3.Connection,
    query: str | None,
    status: str | None,
    claim_type: str | None,
    sort: str,
) -> dict:
    """Return filtered queue rows plus status counts for the filter chips."""

    rows = repository.list_ops_claims(connection, query, status, claim_type, sort)
    return {
        "items": [ops_queue_row(row) for row in rows],
        "total": len(rows),
        "counts_by_status": repository.counts_by_status(connection),
    }


def add_photos(
    connection: sqlite3.Connection,
    claim_id: str,
    policy_id: str | None,
    uploads: list[PendingPhoto],
    settings: Settings,
    now: datetime | None = None,
) -> dict:
    """Validate and store damage photos, then hand the action back to ops."""

    row = repository.get_claim_row(connection, claim_id)
    if row is None or (policy_id is not None and row["policy_id"] != policy_id):
        raise NotFoundError("Claim not found.")
    if not uploads:
        raise ValidationError("Select at least one photo.")
    if len(uploads) > settings.max_files_per_upload:
        raise ValidationError(f"Upload at most {settings.max_files_per_upload} photos at a time.")
    if repository.count_photos(connection, claim_id) + len(uploads) > settings.max_photos_per_claim:
        raise ValidationError(f"A claim can hold at most {settings.max_photos_per_claim} photos.")

    validated: list[tuple[str, str, bytes]] = []
    for upload in uploads:
        if len(upload.content) > settings.max_upload_bytes:
            raise UploadTooLargeError(
                f"Each photo must be {size_limit_text(settings.max_upload_bytes)} or smaller."
            )
        try:
            media_type = validate_image(upload.content)
        except PhotoValidationError as exc:
            raise ValidationError(str(exc)) from exc
        validated.append((safe_filename(upload.filename), media_type, upload.content))

    timestamp = _clean_timestamp(now)
    with transaction(connection):
        for filename, media_type, content in validated:
            connection.execute(
                """
                INSERT INTO claim_photos (
                    photo_id, claim_id, filename, media_type, size_bytes, content, uploaded_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f"PH-{uuid.uuid4().hex[:12]}",
                    claim_id,
                    filename,
                    media_type,
                    len(content),
                    content,
                    timestamp,
                ),
            )
        connection.execute(
            """
            INSERT INTO claim_documents (claim_id, document_type, source)
            VALUES (?, 'PHOTOS', 'derived')
            ON CONFLICT (claim_id, document_type) DO UPDATE SET source = 'derived'
            """,
            (claim_id,),
        )
        repository.insert_event(
            connection,
            claim_id,
            timestamp,
            "customer",
            "PHOTOS_UPLOADED",
            public_message=UPLOAD_RECEIVED_PUBLIC_MESSAGE,
        )
        if row["next_action_owner"] == "customer" and row["next_action_type"] == "upload_photos":
            connection.execute(
                """
                UPDATE claims SET next_action_owner = 'ops', next_action_type = 'review_claim',
                    next_action_text = ?, updated_at = ?
                WHERE claim_id = ?
                """,
                (
                    "Evidence received. The reviewer will check the theft claim."
                    if row["claim_type"] == "theft"
                    else "Photos received. The reviewer will check the damage.",
                    timestamp,
                    claim_id,
                ),
            )
        else:
            connection.execute(
                "UPDATE claims SET updated_at = ? WHERE claim_id = ?", (timestamp, claim_id)
            )

    refreshed = repository.get_claim_row(connection, claim_id)
    if refreshed is None:  # pragma: no cover
        raise NotFoundError("Claim not found after upload.")
    photos = serialize_photos(
        repository.list_photos(connection, claim_id), claim_id, CUSTOMER_PHOTO_PREFIX
    )
    return {
        "claim_id": claim_id,
        "status": refreshed["status"],
        "status_label": claim_summary(refreshed)["status_label"],
        "next_action": {
            "owner": refreshed["next_action_owner"],
            "type": refreshed["next_action_type"],
            "text": refreshed["next_action_text"],
        },
        "photos": photos,
    }


def get_photo(
    connection: sqlite3.Connection, claim_id: str, photo_id: str, policy_id: str | None
) -> sqlite3.Row:
    """Return photo bytes only for a claim the caller may see."""

    claim = repository.get_claim_row(connection, claim_id)
    if claim is None or (policy_id is not None and claim["policy_id"] != policy_id):
        raise NotFoundError("Photo not found.")
    photo = repository.get_photo(connection, claim_id, photo_id)
    if photo is None:
        raise NotFoundError("Photo not found.")
    return photo


def update_claim(
    connection: sqlite3.Connection,
    claim_id: str,
    payload: ClaimUpdate,
    now: datetime | None = None,
) -> dict:
    """Apply a reviewer change and append one audit event in the same transaction."""

    row = repository.get_claim_row(connection, claim_id)
    if row is None:
        raise NotFoundError("Claim not found.")

    supplied = payload.model_fields_set
    current_owner = row["next_action_owner"]
    current_type = row["next_action_type"]
    current_text = row["next_action_text"]

    if "next_action_owner" in supplied and payload.next_action_owner is None:
        if any(
            field in supplied and getattr(payload, field)
            for field in ("next_action_type", "next_action_text")
        ):
            raise ValidationError("A next action needs an owner.")
        new_owner, new_type, new_text = None, None, None
    else:
        new_owner = payload.next_action_owner if "next_action_owner" in supplied else current_owner
        new_type = payload.next_action_type if "next_action_type" in supplied else current_type
        new_text = payload.next_action_text if "next_action_text" in supplied else current_text
        if new_owner is None and (new_type or new_text):
            raise ValidationError("A next action needs an owner.")

    new_status = payload.status if "status" in supplied else row["status"]
    status_changed = new_status != row["status"]
    action_changed = (new_owner, new_type, new_text) != (
        current_owner,
        current_type,
        current_text,
    )
    public_message = payload.public_message if "public_message" in supplied else None
    internal_note = payload.internal_note if "internal_note" in supplied else None
    public_message = public_message.strip() if public_message else None
    internal_note = internal_note.strip() if internal_note else None

    if not status_changed and not action_changed and not public_message and not internal_note:
        raise ValidationError("Nothing to update. Change the status, next action or add a note.")

    if status_changed and not public_message:
        public_message = STATUS_PUBLIC_MESSAGES.get(new_status)

    if status_changed:
        event_type = "STATUS_CHANGED"
    elif action_changed:
        event_type = "ACTION_UPDATED"
    elif internal_note and not public_message:
        event_type = "INTERNAL_NOTE"
    else:
        event_type = "MESSAGE_ADDED"

    timestamp = _clean_timestamp(now)
    with transaction(connection):
        if status_changed:
            connection.execute(
                """
                UPDATE claims SET status = ?, status_updated_at = ?, reminders_sent = 0,
                    last_reminder_at = NULL, updated_at = ?
                WHERE claim_id = ?
                """,
                (new_status, timestamp, timestamp, claim_id),
            )
        connection.execute(
            """
            UPDATE claims SET next_action_owner = ?, next_action_type = ?, next_action_text = ?,
                updated_at = ?
            WHERE claim_id = ?
            """,
            (new_owner, new_type, new_text, timestamp, claim_id),
        )
        repository.insert_event(
            connection,
            claim_id,
            timestamp,
            "ops",
            event_type,
            from_status=row["status"] if status_changed else None,
            to_status=new_status if status_changed else None,
            public_message=public_message,
            internal_note=internal_note,
        )

    return get_ops_claim(connection, claim_id)
