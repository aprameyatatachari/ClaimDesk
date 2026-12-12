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


def list_claim_flags(connection: sqlite3.Connection, claim_id: str) -> list[dict]:
    """Return the flags the engine recorded for a claim, with their reasons."""

    return [
        {"flag": row["flag"], "reason": row["reason"]}
        for row in connection.execute(
            "SELECT flag, reason FROM claim_flags WHERE claim_id = ? ORDER BY rowid",
            (claim_id,),
        )
    ]


def list_outbox(connection: sqlite3.Connection, claim_id: str) -> list[dict]:
    """Return the notifications queued for a claim, oldest first."""

    return [
        {
            "template": row["template"],
            "recipient": row["recipient"],
            "created_at": row["created_at"],
        }
        for row in connection.execute(
            """
            SELECT template, recipient, created_at FROM notification_outbox
            WHERE claim_id = ? ORDER BY notification_id
            """,
            (claim_id,),
        )
    ]


def queue_notification(
    connection: sqlite3.Connection,
    claim_id: str,
    template: str,
    recipient: str,
    payload: dict[str, object],
    created_at: str,
) -> None:
    """Append one message to the outbox. Caller owns the transaction."""

    connection.execute(
        """
        INSERT INTO notification_outbox (
            claim_id, template, recipient, payload_json, created_at
        ) VALUES (?, ?, ?, ?, ?)
        """,
        (
            claim_id,
            template,
            recipient,
            json.dumps({"claim_id": claim_id, **payload}, ensure_ascii=False, sort_keys=True),
            created_at,
        ),
    )


def record_reminder(connection: sqlite3.Connection, claim_id: str, timestamp: str) -> None:
    """Count one reminder and stamp the time it was sent."""

    connection.execute(
        """
        UPDATE claims SET reminders_sent = reminders_sent + 1, last_reminder_at = ?,
            updated_at = ?
        WHERE claim_id = ?
        """,
        (timestamp, timestamp, claim_id),
    )


def auto_close_claim(connection: sqlite3.Connection, claim_id: str, timestamp: str) -> None:
    """Move a silent DOCS_PENDING claim to AUTO_CLOSED with no open action."""

    connection.execute(
        """
        UPDATE claims SET status = 'AUTO_CLOSED', status_updated_at = ?, reminders_sent = 0,
            last_reminder_at = NULL, next_action_owner = NULL, next_action_type = NULL,
            next_action_text = NULL, updated_at = ?
        WHERE claim_id = ?
        """,
        (timestamp, timestamp, claim_id),
    )


def sla_candidates(connection: sqlite3.Connection, statuses: tuple[str, ...]) -> list[sqlite3.Row]:
    """Return claims the SLA job may act on, in a stable claim-ID order."""

    placeholders = ", ".join("?" for _ in statuses)
    return list(
        connection.execute(
            f"""
            SELECT claim_id, status, reminders_sent, status_updated_at, last_reminder_at
            FROM claims WHERE status IN ({placeholders})
            ORDER BY claim_id
            """,
            statuses,
        )
    )


def has_notification_since(
    connection: sqlite3.Connection, claim_id: str, template: str, created_at: str
) -> bool:
    """Return whether a template was already queued from a point in time onwards.

    SLA breach alerts are not naturally stateful, so the job uses this to send
    them once per review stint instead of on every run.
    """

    return (
        connection.execute(
            """
            SELECT 1 FROM notification_outbox
            WHERE claim_id = ? AND template = ? AND created_at >= ?
            """,
            (claim_id, template, created_at),
        ).fetchone()
        is not None
    )


def has_notification(connection: sqlite3.Connection, claim_id: str, template: str) -> bool:
    """Return whether a template was ever queued for the claim.

    Re-triage uses this so a claim never receives the same message twice.
    """

    return (
        connection.execute(
            "SELECT 1 FROM notification_outbox WHERE claim_id = ? AND template = ?",
            (claim_id, template),
        ).fetchone()
        is not None
    )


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
        queue_notification(
            connection, claim_id, draft.template, draft.recipient, draft.payload, created_at
        )


def replace_evaluation(
    connection: sqlite3.Connection,
    claim_id: str,
    evaluation: ClaimEvaluation,
    created_at: str,
) -> None:
    """Swap stored flags for a re-triage, queueing only unseen notifications.

    A claim that was already acknowledged or asked for documents must not
    receive the same message again just because the engine ran a second time.
    """

    connection.execute("DELETE FROM claim_flags WHERE claim_id = ?", (claim_id,))
    for flag in evaluation.flags:
        connection.execute(
            "INSERT INTO claim_flags (claim_id, flag, reason) VALUES (?, ?, ?)",
            (claim_id, flag, evaluation.flag_reasons[flag]),
        )

    for draft in evaluation.notifications:
        if not has_notification(connection, claim_id, draft.template):
            queue_notification(
                connection, claim_id, draft.template, draft.recipient, draft.payload, created_at
            )
