"""Turn database rows into the API's explicit response shapes."""

from __future__ import annotations

import sqlite3

from app.domain import (
    CLAIM_TYPE_LABELS,
    DOCUMENT_LABELS,
    DOCUMENT_TYPES,
    PART_TYPE_LABELS,
    REQUIRED_DOCUMENTS,
    status_label,
)


def missing_documents(claim_type: str, documents: list[dict]) -> list[str]:
    """List the B1 documents that are still absent from a claim."""

    submitted = {document["document_type"] for document in documents if document["submitted"]}
    return [
        document_type
        for document_type in REQUIRED_DOCUMENTS.get(claim_type, ())
        if document_type not in submitted
    ]


def paise_to_inr(amount_paise: int) -> int:
    """Convert stored paise to whole rupees for the API contract."""

    return int(amount_paise) // 100


def next_action(row: sqlite3.Row) -> dict:
    """Build the next-action object from a claim row."""

    return {
        "owner": row["next_action_owner"],
        "type": row["next_action_type"],
        "text": row["next_action_text"],
    }


# The rejection recommendation is an internal triage outcome for a human to
# confirm; to the customer the claim is simply still being reviewed.
CUSTOMER_STATUS_LABELS: dict[str, str] = {
    "REJECT_RECOMMENDED": "In review",
}

CUSTOMER_REVIEW_TEXT = "The claims team is reviewing your claim. No action is needed from you."


def customer_status_label(status: str) -> str:
    """Return the status name a customer may see, without internal states."""

    return CUSTOMER_STATUS_LABELS.get(status, status_label(status))


def customer_next_action(row: sqlite3.Row) -> dict:
    """Build the next action for the customer, hiding ops-facing instructions.

    Ops action text such as "Confirm the rejection recommendation" is an
    internal instruction and must never reach the customer.
    """

    owner = row["next_action_owner"]
    if owner == "customer":
        return {
            "owner": owner,
            "type": row["next_action_type"],
            "text": row["next_action_text"],
        }
    if owner is None:
        return {"owner": None, "type": None, "text": None}
    return {"owner": "ops", "type": row["next_action_type"], "text": CUSTOMER_REVIEW_TEXT}


def policy_summary_from_claim(row: sqlite3.Row) -> dict:
    """Build a policy summary from the aliased claim query."""

    return {
        "policy_no": row["p_policy_no"],
        "holder_first_name": row["p_holder_first_name"],
        "city": row["p_city"],
        "make_model": row["p_make_model"],
        "reg_no": row["p_reg_no"],
        "first_registration_date": row["p_first_registration_date"],
        "idv_inr": row["p_idv_inr"],
        "start_date": row["p_start_date"],
        "end_date": row["p_end_date"],
        "zero_dep_addon": bool(row["p_zero_dep_addon"]),
        "ncb_percent": row["p_ncb_percent"],
    }


def garage_summary_from_claim(row: sqlite3.Row) -> dict | None:
    """Build a garage summary from the aliased claim query, or none for theft."""

    if row["garage_id"] is None:
        return None
    return {
        "garage_id": row["garage_id"],
        "name": row["g_name"],
        "city": row["g_city"],
        "network": bool(row["g_network"]),
    }


def serialize_estimate(lines: list[sqlite3.Row]) -> list[dict]:
    """Match each stored line with its display label and rupee amount."""

    return [
        {
            "item": line["item"],
            "part_type": line["part_type"],
            "part_type_label": PART_TYPE_LABELS.get(line["part_type"], line["part_type"].title()),
            "amount_inr": paise_to_inr(line["amount_paise"]),
        }
        for line in lines
    ]


def serialize_documents(claim_type: str, rows: list[sqlite3.Row]) -> list[dict]:
    """Merge required guidance with the documents recorded for the claim."""

    recorded = {row["document_type"]: row["source"] for row in rows}
    required = set(REQUIRED_DOCUMENTS.get(claim_type, ()))
    ordered = [
        document_type
        for document_type in DOCUMENT_TYPES
        if document_type in required or document_type in recorded
    ]
    return [
        {
            "document_type": document_type,
            "label": DOCUMENT_LABELS[document_type],
            "source": recorded.get(document_type, ""),
            "submitted": document_type in recorded,
            "required": document_type in required,
        }
        for document_type in ordered
    ]


def serialize_photos(rows: list[sqlite3.Row], claim_id: str, url_prefix: str) -> list[dict]:
    """Build photo metadata with a claim-scoped URL."""

    return [
        {
            "photo_id": row["photo_id"],
            "filename": row["filename"],
            "media_type": row["media_type"],
            "size_bytes": row["size_bytes"],
            "uploaded_at": row["uploaded_at"],
            "url": f"{url_prefix}/{claim_id}/photos/{row['photo_id']}",
        }
        for row in rows
    ]


def serialize_uploaded_documents(
    rows: list[sqlite3.Row], claim_id: str, url_prefix: str
) -> list[dict]:
    """Build uploaded document metadata with a claim-scoped URL."""

    return [
        {
            "document_type": row["document_type"],
            "label": DOCUMENT_LABELS.get(row["document_type"], row["document_type"]),
            "filename": row["filename"],
            "media_type": row["media_type"],
            "size_bytes": row["size_bytes"],
            "uploaded_at": row["uploaded_at"],
            "url": f"{url_prefix}/{claim_id}/documents/{row['file_id']}",
        }
        for row in rows
    ]


def serialize_events(rows: list[sqlite3.Row], include_internal: bool) -> list[dict]:
    """Build timeline rows, hiding ops-only notes from customer responses."""

    return [
        {
            "event_id": row["event_id"],
            "occurred_at": row["occurred_at"],
            "actor": row["actor"],
            "event_type": row["event_type"],
            "from_status": row["from_status"],
            "to_status": row["to_status"],
            "public_message": row["public_message"],
            "internal_note": row["internal_note"] if include_internal else None,
        }
        for row in rows
    ]


def serialize_public_events(rows: list[sqlite3.Row]) -> list[dict]:
    """Build timeline rows with no internal field at all."""

    return [
        {
            "event_id": row["event_id"],
            "occurred_at": row["occurred_at"],
            "actor": row["actor"],
            "event_type": row["event_type"],
            "from_status": row["from_status"],
            "to_status": row["to_status"],
            "public_message": row["public_message"],
        }
        for row in rows
    ]


def claim_summary(row: sqlite3.Row) -> dict:
    """Build the shared claim summary used by ops lists and details."""

    return {
        "claim_id": row["claim_id"],
        "claim_type": row["claim_type"],
        "claim_type_label": CLAIM_TYPE_LABELS.get(row["claim_type"], row["claim_type"].title()),
        "incident_date": row["incident_date"],
        "status": row["status"],
        "status_label": status_label(row["status"]),
        "next_action": next_action(row),
        "garage": garage_summary_from_claim(row),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "photo_count": row["photo_count"],
        "garage_repair_estimate_inr": paise_to_inr(row["estimate_paise"]),
    }


def customer_summary(row: sqlite3.Row) -> dict:
    """Build the claim summary for customer views, without internal states.

    The raw status vocabulary names ops workflow (an unconfirmed rejection
    recommendation, for example); the customer sees plain outcomes instead.
    """

    return {
        "claim_id": row["claim_id"],
        "claim_type": row["claim_type"],
        "claim_type_label": CLAIM_TYPE_LABELS.get(row["claim_type"], row["claim_type"].title()),
        "incident_date": row["incident_date"],
        "status": row["status"],
        "status_label": customer_status_label(row["status"]),
        "next_action": customer_next_action(row),
        "garage": garage_summary_from_claim(row),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "photo_count": row["photo_count"],
        "garage_repair_estimate_inr": paise_to_inr(row["estimate_paise"]),
    }


def customer_detail(
    row: sqlite3.Row,
    documents: list[dict],
    estimate_lines: list[dict],
    uploaded_documents: list[dict],
    photos: list[dict],
    timeline: list[dict],
) -> dict:
    """Build the full public claim projection for the customer app."""

    return {
        **customer_summary(row),
        "description": row["description"],
        "policy": policy_summary_from_claim(row),
        "documents": documents,
        "missing_documents": missing_documents(row["claim_type"], documents),
        "estimate_lines": estimate_lines,
        "estimated_payable_inr": row["estimated_payable_inr"],
        "ncb_at_stake_inr": row["ncb_at_stake_inr"],
        "decision_reason": row["decision_reason"],
        "ncb_decision": row["ncb_decision"],
        "uploaded_documents": uploaded_documents,
        "photos": photos,
        "timeline": timeline,
    }


def claim_status(row: sqlite3.Row, timeline: list[dict]) -> dict:
    """Build the public status lookup without any personal or vehicle data."""

    return {
        "claim_id": row["claim_id"],
        "claim_type": row["claim_type"],
        "claim_type_label": CLAIM_TYPE_LABELS.get(row["claim_type"], row["claim_type"].title()),
        "status": row["status"],
        "status_label": customer_status_label(row["status"]),
        "status_updated_at": row["status_updated_at"],
        "next_action": customer_next_action(row),
        "timeline": timeline,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def ops_queue_row(row: sqlite3.Row) -> dict:
    """Build one row of the ops queue."""

    return {
        "claim_id": row["claim_id"],
        "policy_no": row["p_policy_no"],
        "holder_first_name": row["p_holder_first_name"],
        "make_model": row["p_make_model"],
        "reg_no": row["p_reg_no"],
        "claim_type": row["claim_type"],
        "claim_type_label": CLAIM_TYPE_LABELS.get(row["claim_type"], row["claim_type"].title()),
        "status": row["status"],
        "status_label": status_label(row["status"]),
        "next_action": next_action(row),
        "garage_name": row["g_name"],
        "submitted_at": row["created_at"],
        "photo_count": row["photo_count"],
        "garage_repair_estimate_inr": paise_to_inr(row["estimate_paise"]),
    }


def ops_detail(
    row: sqlite3.Row,
    documents: list[dict],
    estimate_lines: list[dict],
    uploaded_documents: list[dict],
    photos: list[dict],
    timeline: list[dict],
    flags: list[dict],
    notifications: list[dict],
) -> dict:
    """Build the full claim record for the reviewer, including internal notes."""

    return {
        "claim_id": row["claim_id"],
        "policy": policy_summary_from_claim(row),
        "garage": garage_summary_from_claim(row),
        "claim_type": row["claim_type"],
        "claim_type_label": CLAIM_TYPE_LABELS.get(row["claim_type"], row["claim_type"].title()),
        "incident_date": row["incident_date"],
        "reported_at": row["reported_at"],
        "description": row["description"],
        "status": row["status"],
        "status_label": status_label(row["status"]),
        "status_updated_at": row["status_updated_at"],
        "next_action": next_action(row),
        "declarations": {
            "driver_had_valid_licence": bool(row["driver_had_valid_licence"]),
            "alcohol_involved": bool(row["alcohol_involved"]),
            "commercial_use": bool(row["commercial_use"]),
            "cause": row["incident_cause"],
        },
        "documents": documents,
        "missing_documents": missing_documents(row["claim_type"], documents),
        "estimate_lines": estimate_lines,
        "garage_repair_estimate_inr": paise_to_inr(row["estimate_paise"]),
        "approved_amount_inr": row["approved_amount_inr"],
        "estimated_payable_inr": row["estimated_payable_inr"],
        "ncb_at_stake_inr": row["ncb_at_stake_inr"],
        "decision_rule": row["decision_rule"],
        "decision_reason": row["decision_reason"],
        "ncb_decision": row["ncb_decision"],
        "flags": flags,
        "notifications": notifications,
        "uploaded_documents": uploaded_documents,
        "photos": photos,
        "timeline": timeline,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }
