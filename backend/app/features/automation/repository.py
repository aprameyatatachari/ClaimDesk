"""Persistence for automation decisions, flags and the notification outbox."""

from __future__ import annotations

import json
import sqlite3
from datetime import date

from app.features.automation.models import ClaimEvaluation, ExistingClaim


def load_existing_claims(
    connection: sqlite3.Connection, policy_id: str, exclude_claim_id: str | None = None
) -> list[ExistingClaim]:
    """Return the policy's claims, excluding the one being evaluated if needed."""

    sql = "SELECT claim_id, incident_date, status FROM claims WHERE policy_id = ?"
    parameters: list[object] = [policy_id]
    if exclude_claim_id is not None:
        sql += " AND claim_id != ?"
        parameters.append(exclude_claim_id)

    return [
        ExistingClaim(
            claim_id=row["claim_id"],
            incident_date=date.fromisoformat(row["incident_date"]),
            status=row["status"],
        )
        for row in connection.execute(sql, parameters)
    ]


def store_evaluation(
    connection: sqlite3.Connection,
    claim_id: str,
    evaluation: ClaimEvaluation,
    created_at: str,
) -> None:
    """Persist flags and outbox drafts. Caller owns the transaction."""

    for flag in evaluation.flags:
        connection.execute(
            """
            INSERT INTO claim_flags (claim_id, flag, reason)
            VALUES (?, ?, ?)
            """,
            (claim_id, flag, evaluation.flag_reasons[flag]),
        )

    for draft in evaluation.notifications:
        payload = {"claim_id": claim_id, **draft.payload}
        connection.execute(
            """
            INSERT INTO notification_outbox (
                claim_id, template, recipient, payload_json, created_at
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (
                claim_id,
                draft.template,
                draft.recipient,
                json.dumps(payload, ensure_ascii=False, sort_keys=True),
                created_at,
            ),
        )
