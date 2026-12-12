"""Claim filing, tracking, upload and review business logic."""

from __future__ import annotations

import sqlite3
import uuid
from dataclasses import dataclass
from datetime import date, datetime

from app.clock import now_naive
from app.config import Settings
from app.db import transaction
from app.domain import (
    CLAIM_FILED_PUBLIC_MESSAGE,
    DOCUMENT_LABELS,
    DOCUMENT_RECEIVED_PUBLIC_MESSAGE,
    STATUS_PUBLIC_MESSAGES,
    UPLOAD_RECEIVED_PUBLIC_MESSAGE,
)
from app.errors import ConflictError, NotFoundError, UploadTooLargeError, ValidationError
from app.features.automation import (
    ClaimEvaluation,
    ClaimFacts,
    EstimateLineFacts,
    PolicyFacts,
    evaluate_claim,
    list_claim_flags,
    list_outbox,
    load_existing_claims,
    missing_documents,
    replace_evaluation,
    store_evaluation,
)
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
    serialize_uploaded_documents,
)
from app.features.claims.serializers import missing_documents as missing_from_documents
from app.features.garages import garage_summary, get_garage
from app.features.policies import get_policy_by_number
from app.schemas import ClaimCreate, ClaimUpdate

CUSTOMER_PHOTO_PREFIX = "/api/customer/claims"
OPS_PHOTO_PREFIX = "/api/ops/claims"

# Document types a customer may attach as a file. Photos upload separately.
UPLOADABLE_DOCUMENT_TYPES: tuple[str, ...] = (
    "RC",
    "DRIVING_LICENCE",
    "REPAIR_ESTIMATE",
    "FIR",
    "BOTH_KEYS",
)
# Closed states accept no new evidence or decisions.
TERMINAL_STATUSES: frozenset[str] = frozenset(
    {"APPROVED", "SETTLED", "REJECTED", "REJECT_RECOMMENDED", "AUTO_CLOSED"}
)

PROCEED_PUBLIC_MESSAGE = "Thanks for confirming. Your claim is now with the claims team."
WITHDRAW_PUBLIC_MESSAGE = (
    "You chose not to continue with this claim. It is closed and your no-claim bonus is unaffected."
)


@dataclass(frozen=True)
class PendingPhoto:
    """One uploaded file already read into memory."""

    filename: str
    content: bytes


def _clean_timestamp(value: datetime | None) -> str:
    if value is None:
        return now_naive().isoformat()
    return value.replace(tzinfo=None, microsecond=0).isoformat()


def _policy_facts(policy: sqlite3.Row) -> PolicyFacts:
    return PolicyFacts(
        policy_id=policy["policy_id"],
        policy_no=policy["policy_no"],
        idv_inr=policy["idv_inr"],
        start_date=date.fromisoformat(policy["start_date"]),
        end_date=date.fromisoformat(policy["end_date"]),
        first_registration_date=date.fromisoformat(policy["first_registration_date"]),
        zero_dep_addon=bool(policy["zero_dep_addon"]),
        ncb_percent=policy["ncb_percent"],
        base_od_premium_inr=policy["base_od_premium_inr"],
    )


def _claim_facts(
    payload: ClaimCreate,
    policy: sqlite3.Row,
    garage: sqlite3.Row | None,
    reported_at: str,
    claim_id: str | None,
) -> ClaimFacts:
    return ClaimFacts(
        claim_id=claim_id,
        policy=_policy_facts(policy),
        claim_type=payload.claim_type,
        incident_date=payload.incident_date,
        reported_date=datetime.fromisoformat(reported_at).date(),
        garage_network=bool(garage["network"]) if garage is not None else False,
        documents_submitted=frozenset(payload.documents_submitted),
        estimate=tuple(
            EstimateLineFacts(item=line.item, part_type=line.part_type, amount_inr=line.amount_inr)
            for line in payload.estimate
        ),
        driver_had_valid_licence=payload.declarations.driver_had_valid_licence,
        alcohol_involved=payload.declarations.alcohol_involved,
        commercial_use=payload.declarations.commercial_use,
        cause=payload.declarations.cause,
    )


def _documents_action(missing: tuple[str, ...], claim_type: str) -> tuple[str, str, str]:
    missing_labels = ", ".join(DOCUMENT_LABELS.get(document, document) for document in missing)
    text = f"Upload the missing documents: {missing_labels}."
    if claim_type == "theft":
        text += " Add CCTV, dashcam or doorbell footage showing the vehicle being taken."
    return "customer", "provide_documents", text


def _next_action(
    evaluation: ClaimEvaluation, claim_type: str
) -> tuple[str | None, str | None, str | None]:
    if evaluation.status == "DOCS_PENDING":
        return _documents_action(evaluation.missing_documents, claim_type)
    if evaluation.status == "CUSTOMER_CONFIRMATION_PENDING":
        return (
            "customer",
            "confirm_ncb",
            "The no-claim bonus at stake is higher than the estimated payout. "
            "Tell us whether you want to proceed.",
        )
    if evaluation.status == "MANUAL_REVIEW":
        return "ops", "review_claim", "Review the evidence and decide the next step."
    if evaluation.status == "SENIOR_REVIEW":
        return "ops", "review_claim", "Review the claim; it needs a senior decision."
    if evaluation.status == "REJECT_RECOMMENDED":
        return (
            "ops",
            "review_claim",
            "Confirm the rejection recommendation. No customer message has been sent.",
        )
    return None, None, None


def _policy_facts_from_claim_row(row: sqlite3.Row) -> PolicyFacts:
    """Build the policy facts from a joined claim row's aliased columns."""

    return PolicyFacts(
        policy_id=row["policy_id"],
        policy_no=row["p_policy_no"],
        idv_inr=row["p_idv_inr"],
        start_date=date.fromisoformat(row["p_start_date"]),
        end_date=date.fromisoformat(row["p_end_date"]),
        first_registration_date=date.fromisoformat(row["p_first_registration_date"]),
        zero_dep_addon=bool(row["p_zero_dep_addon"]),
        ncb_percent=row["p_ncb_percent"],
        base_od_premium_inr=row["p_base_od_premium_inr"],
    )


def _stored_claim_facts(connection: sqlite3.Connection, row: sqlite3.Row) -> ClaimFacts:
    """Rebuild the engine's view of a stored claim from the database."""

    documents = frozenset(
        document["document_type"]
        for document in repository.list_documents(connection, row["claim_id"])
    )
    lines = repository.list_estimate_lines(connection, row["claim_id"])
    return ClaimFacts(
        claim_id=row["claim_id"],
        policy=_policy_facts_from_claim_row(row),
        claim_type=row["claim_type"],
        incident_date=date.fromisoformat(row["incident_date"]),
        reported_date=datetime.fromisoformat(row["reported_at"]).date(),
        garage_network=bool(row["g_network"]) if row["g_network"] is not None else False,
        documents_submitted=documents,
        estimate=tuple(
            EstimateLineFacts(
                item=line["item"],
                part_type=line["part_type"],
                amount_inr=line["amount_paise"] // 100,
            )
            for line in lines
        ),
        driver_had_valid_licence=bool(row["driver_had_valid_licence"]),
        alcohol_involved=bool(row["alcohol_involved"]),
        commercial_use=bool(row["commercial_use"]),
        cause=row["incident_cause"],
    )


def _apply_evaluation(
    connection: sqlite3.Connection, row: sqlite3.Row, evaluation: ClaimEvaluation, timestamp: str
) -> None:
    """Persist a re-triage: status, action, decision, payout, flags and outbox.

    Used whenever a claim's facts change while it sits in DOCS_PENDING, so the
    engine — not the upload code — decides the new status. Caller owns the
    transaction.
    """

    claim_id = row["claim_id"]
    owner, action_type, action_text = _next_action(evaluation, row["claim_type"])
    approved_amount = (
        evaluation.estimated_payable_inr if evaluation.status == "FAST_TRACK_APPROVED" else None
    )
    connection.execute(
        """
        UPDATE claims SET status = ?, status_updated_at = ?, reminders_sent = 0,
            last_reminder_at = NULL, next_action_owner = ?, next_action_type = ?,
            next_action_text = ?, approved_amount_inr = ?, estimated_payable_inr = ?,
            ncb_at_stake_inr = ?, decision_rule = ?, decision_reason = ?, updated_at = ?
        WHERE claim_id = ?
        """,
        (
            evaluation.status,
            timestamp,
            owner,
            action_type,
            action_text,
            approved_amount,
            evaluation.estimated_payable_inr,
            evaluation.ncb_at_stake_inr,
            evaluation.decision_rule,
            evaluation.decision_reason,
            timestamp,
            claim_id,
        ),
    )
    replace_evaluation(connection, claim_id, evaluation, timestamp)


def _retriage_if_docs_complete(
    connection: sqlite3.Connection, row: sqlite3.Row, timestamp: str
) -> bool:
    """Re-run the engine when a DOCS_PENDING claim's paperwork is complete.

    Returns True when the claim moved on; otherwise the caller refreshes the
    missing-documents action text.
    """

    documents = frozenset(
        document["document_type"]
        for document in repository.list_documents(connection, row["claim_id"])
    )
    if missing_documents(row["claim_type"], documents):
        return False
    evaluation = evaluate_claim(
        _stored_claim_facts(connection, row),
        load_existing_claims(connection, row["policy_id"], row["claim_id"]),
    )
    _apply_evaluation(connection, row, evaluation, timestamp)
    return True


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
    """File a claim, run the Level 2 rules and record the first public event."""

    policy = _resolve_policy(connection, payload, session_policy)
    # A stolen vehicle has no repairing garage, even if a caller sends one.
    garage_id = None if payload.claim_type == "theft" else payload.garage_id
    garage = get_garage(connection, garage_id) if garage_id else None
    if garage_id and garage is None:
        raise NotFoundError("Garage not found.")

    timestamp = _clean_timestamp(now)
    reported_at = _clean_timestamp(payload.reported_at) if payload.reported_at else timestamp
    documents = list(dict.fromkeys(payload.documents_submitted))

    with transaction(connection):
        claim_id = payload.claim_id or repository.allocate_claim_id(connection)
        if repository.claim_exists(connection, claim_id):
            raise ConflictError(f"Claim {claim_id} already exists.")

        evaluation = evaluate_claim(
            _claim_facts(payload, policy, garage, reported_at, claim_id),
            load_existing_claims(connection, policy["policy_id"], claim_id),
        )
        next_owner, next_type, next_text = _next_action(evaluation, payload.claim_type)
        approved_amount = (
            evaluation.estimated_payable_inr if evaluation.status == "FAST_TRACK_APPROVED" else None
        )

        connection.execute(
            """
            INSERT INTO claims (
                claim_id, policy_id, garage_id, claim_type, incident_date, reported_at,
                description, status, status_updated_at, next_action_owner, next_action_type,
                next_action_text, driver_had_valid_licence, alcohol_involved, commercial_use,
                incident_cause, reminders_sent, last_reminder_at, approved_amount_inr,
                estimated_payable_inr, ncb_at_stake_inr, decision_rule, decision_reason,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, NULL, ?, ?, ?, ?, ?,
                      ?, ?)
            """,
            (
                claim_id,
                policy["policy_id"],
                garage_id,
                payload.claim_type,
                payload.incident_date.isoformat(),
                reported_at,
                payload.description,
                evaluation.status,
                timestamp,
                next_owner,
                next_type,
                next_text,
                int(payload.declarations.driver_had_valid_licence),
                int(payload.declarations.alcohol_involved),
                int(payload.declarations.commercial_use),
                payload.declarations.cause,
                approved_amount,
                evaluation.estimated_payable_inr,
                evaluation.ncb_at_stake_inr,
                evaluation.decision_rule,
                evaluation.decision_reason,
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
        store_evaluation(connection, claim_id, evaluation, timestamp)
        repository.insert_event(
            connection,
            claim_id,
            timestamp,
            "customer",
            "CLAIM_FILED",
            to_status=evaluation.status,
            public_message=f"{CLAIM_FILED_PUBLIC_MESSAGE} Reference {claim_id}.",
        )

    row = repository.get_claim_row(connection, claim_id)
    if row is None:  # pragma: no cover - impossible after a committed insert
        raise NotFoundError("Claim not found after creation.")
    return {
        "claim_id": row["claim_id"],
        "status": row["status"],
        "flags": list(evaluation.flags),
        "estimated_payable_inr": evaluation.estimated_payable_inr,
        "missing_documents": list(evaluation.missing_documents),
        "notifications": [draft.template for draft in evaluation.notifications],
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
) -> tuple[list[dict], list[dict], list[dict], list[dict], list[dict]]:
    documents = serialize_documents(
        row["claim_type"], repository.list_documents(connection, row["claim_id"])
    )
    estimate = serialize_estimate(repository.list_estimate_lines(connection, row["claim_id"]))
    uploaded_documents = serialize_uploaded_documents(
        repository.list_document_files(connection, row["claim_id"]), row["claim_id"], prefix
    )
    photos = serialize_photos(
        repository.list_photos(connection, row["claim_id"]), row["claim_id"], prefix
    )
    events = serialize_events(
        repository.list_events(connection, row["claim_id"], include_internal),
        include_internal,
    )
    return documents, estimate, uploaded_documents, photos, events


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
    return ops_detail(
        row,
        *parts,
        flags=list_claim_flags(connection, claim_id),
        notifications=list_outbox(connection, claim_id),
    )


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
        if row["status"] == "DOCS_PENDING":
            # Paperwork complete: the engine decides what happens next, which
            # can fast-track the claim or raise the NCB advisory (R6).
            if not _retriage_if_docs_complete(connection, row, timestamp):
                documents = frozenset(
                    document["document_type"]
                    for document in repository.list_documents(connection, claim_id)
                )
                remaining = missing_documents(row["claim_type"], documents)
                owner, action_type, action_text = _documents_action(remaining, row["claim_type"])
                connection.execute(
                    """
                    UPDATE claims SET next_action_owner = ?, next_action_type = ?,
                        next_action_text = ?, updated_at = ?
                    WHERE claim_id = ?
                    """,
                    (owner, action_type, action_text, timestamp, claim_id),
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


def get_document(
    connection: sqlite3.Connection, claim_id: str, file_id: str, policy_id: str | None
) -> sqlite3.Row:
    """Return document bytes only for a claim the caller may see."""

    claim = repository.get_claim_row(connection, claim_id)
    if claim is None or (policy_id is not None and claim["policy_id"] != policy_id):
        raise NotFoundError("Document not found.")
    document = repository.get_document_file(connection, claim_id, file_id)
    if document is None:
        raise NotFoundError("Document not found.")
    return document


def add_document(
    connection: sqlite3.Connection,
    claim_id: str,
    policy_id: str,
    document_type: str,
    upload: PendingPhoto,
    settings: Settings,
    now: datetime | None = None,
) -> dict:
    """Store one required document, then re-triage the claim when it completes."""

    row = repository.get_claim_row(connection, claim_id)
    if row is None or row["policy_id"] != policy_id:
        raise NotFoundError("Claim not found.")
    if document_type not in UPLOADABLE_DOCUMENT_TYPES:
        raise ValidationError("That document type cannot be uploaded here.")
    if row["status"] in TERMINAL_STATUSES:
        raise ConflictError("This claim is closed, so documents can no longer be added.")
    if len(upload.content) > settings.max_upload_bytes:
        raise UploadTooLargeError(
            f"The document must be {size_limit_text(settings.max_upload_bytes)} or smaller."
        )
    try:
        media_type = validate_image(upload.content)
    except PhotoValidationError as exc:
        raise ValidationError(str(exc)) from exc

    timestamp = _clean_timestamp(now)
    file_id = f"DF-{uuid.uuid4().hex[:12]}"
    with transaction(connection):
        # One current file per document type: a re-upload replaces the old one.
        repository.delete_document_files(connection, claim_id, document_type)
        repository.insert_document_file(
            connection,
            file_id,
            claim_id,
            document_type,
            safe_filename(upload.filename),
            media_type,
            upload.content,
            timestamp,
        )
        connection.execute(
            """
            INSERT INTO claim_documents (claim_id, document_type, source)
            VALUES (?, ?, 'derived')
            ON CONFLICT (claim_id, document_type) DO UPDATE SET source = 'derived'
            """,
            (claim_id, document_type),
        )
        repository.insert_event(
            connection,
            claim_id,
            timestamp,
            "customer",
            "DOCUMENT_UPLOADED",
            public_message=DOCUMENT_RECEIVED_PUBLIC_MESSAGE,
        )
        if row["status"] == "DOCS_PENDING":
            _retriage_or_refresh_action(connection, row, timestamp)
        else:
            connection.execute(
                "UPDATE claims SET updated_at = ? WHERE claim_id = ?", (timestamp, claim_id)
            )

    refreshed = repository.get_claim_row(connection, claim_id)
    if refreshed is None:  # pragma: no cover
        raise NotFoundError("Claim not found after upload.")
    return {
        "claim_id": claim_id,
        "document_type": document_type,
        "file_id": file_id,
        "status": refreshed["status"],
        "status_label": claim_summary(refreshed)["status_label"],
        "next_action": {
            "owner": refreshed["next_action_owner"],
            "type": refreshed["next_action_type"],
            "text": refreshed["next_action_text"],
        },
        "missing_documents": missing_from_documents(
            refreshed["claim_type"],
            serialize_documents(
                refreshed["claim_type"], repository.list_documents(connection, claim_id)
            ),
        ),
        "uploaded_documents": serialize_uploaded_documents(
            repository.list_document_files(connection, claim_id), claim_id, CUSTOMER_PHOTO_PREFIX
        ),
    }


def _retriage_or_refresh_action(
    connection: sqlite3.Connection, row: sqlite3.Row, timestamp: str
) -> None:
    """Complete the re-triage, or refresh the action text when docs are short."""

    if _retriage_if_docs_complete(connection, row, timestamp):
        return
    documents = frozenset(
        document["document_type"]
        for document in repository.list_documents(connection, row["claim_id"])
    )
    remaining = missing_documents(row["claim_type"], documents)
    owner, action_type, action_text = _documents_action(remaining, row["claim_type"])
    connection.execute(
        """
        UPDATE claims SET next_action_owner = ?, next_action_type = ?, next_action_text = ?,
            updated_at = ?
        WHERE claim_id = ?
        """,
        (owner, action_type, action_text, timestamp, row["claim_id"]),
    )


def record_decision(
    connection: sqlite3.Connection,
    claim_id: str,
    policy_id: str,
    decision: str,
    now: datetime | None = None,
) -> dict:
    """Apply the customer's answer to the R6 no-claim-bonus advisory.

    ``proceed`` hands the claim to the ops queue; ``withdraw`` closes it with
    no payout and no effect on the no-claim bonus. The choice is one-shot.
    """

    row = repository.get_claim_row(connection, claim_id)
    if row is None or row["policy_id"] != policy_id:
        raise NotFoundError("Claim not found.")
    if row["status"] != "CUSTOMER_CONFIRMATION_PENDING":
        raise ConflictError("This claim is not waiting for your decision.")

    if decision == "proceed":
        new_status = "MANUAL_REVIEW"
        public_message = PROCEED_PUBLIC_MESSAGE
        owner, action_type, action_text = (
            "ops",
            "review_claim",
            "The customer chose to proceed. Review the evidence and decide the next step.",
        )
    else:
        new_status = "AUTO_CLOSED"
        public_message = WITHDRAW_PUBLIC_MESSAGE
        owner, action_type, action_text = None, None, None

    timestamp = _clean_timestamp(now)
    with transaction(connection):
        connection.execute(
            """
            UPDATE claims SET status = ?, status_updated_at = ?, reminders_sent = 0,
                last_reminder_at = NULL, next_action_owner = ?, next_action_type = ?,
                next_action_text = ?, ncb_decision = ?, updated_at = ?
            WHERE claim_id = ?
            """,
            (new_status, timestamp, owner, action_type, action_text, decision, timestamp, claim_id),
        )
        repository.insert_event(
            connection,
            claim_id,
            timestamp,
            "customer",
            "STATUS_CHANGED",
            from_status="CUSTOMER_CONFIRMATION_PENDING",
            to_status=new_status,
            public_message=public_message,
        )

    return get_customer_claim(connection, claim_id, policy_id)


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
