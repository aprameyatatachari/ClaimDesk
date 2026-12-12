"""The B5 SLA job: reminders, auto-close and review-breach alerts.

The job is pure with respect to time: every decision derives from the ``now``
the caller supplies, so the same database state always yields the same actions.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta

from app.db import transaction
from app.domain import STATUS_PUBLIC_MESSAGES
from app.features.automation.repository import (
    auto_close_claim,
    has_notification_since,
    queue_notification,
    record_reminder,
    sla_candidates,
)

REMINDER_LIMIT = 3
REMINDER_INTERVAL = timedelta(hours=72)
AUTO_CLOSE_AFTER = timedelta(days=15)
REVIEW_BREACH_AFTER = timedelta(hours=48)

REMINDER_SENT = "REMINDER_SENT"
AUTO_CLOSED = "AUTO_CLOSED"
SLA_BREACH = "SLA_BREACH"

SLA_STATUSES: tuple[str, ...] = ("DOCS_PENDING", "MANUAL_REVIEW", "SENIOR_REVIEW")
REVIEW_STATUSES: frozenset[str] = frozenset({"MANUAL_REVIEW", "SENIOR_REVIEW"})


def _parse(timestamp: str | None) -> datetime | None:
    if not timestamp:
        return None
    return datetime.fromisoformat(timestamp)


def sla_action(
    status: str,
    reminders_sent: int,
    status_updated_at: str | None,
    last_reminder_at: str | None,
    now: datetime,
) -> str | None:
    """Return the B5 action for one claim, or None when nothing is due."""

    updated_at = _parse(status_updated_at)
    if updated_at is None:
        return None

    if status == "DOCS_PENDING":
        if reminders_sent < REMINDER_LIMIT:
            last_contact = _parse(last_reminder_at) or updated_at
            if now - last_contact >= REMINDER_INTERVAL:
                return REMINDER_SENT
            return None
        if now - updated_at >= AUTO_CLOSE_AFTER:
            return AUTO_CLOSED
        return None

    if status in REVIEW_STATUSES and now - updated_at > REVIEW_BREACH_AFTER:
        return SLA_BREACH
    return None


def _iso(now: datetime) -> str:
    return now.replace(microsecond=0).isoformat()


def _apply(connection: sqlite3.Connection, claim_id: str, action: str, now: datetime) -> None:
    timestamp = _iso(now)

    if action == REMINDER_SENT:
        record_reminder(connection, claim_id, timestamp)
        queue_notification(
            connection,
            claim_id,
            "REMINDER",
            "customer",
            {"claim_id": claim_id},
            timestamp,
        )
        connection.execute(
            """
            INSERT INTO claim_events (
                claim_id, occurred_at, actor, event_type, public_message
            ) VALUES (?, ?, 'system', 'REMINDER_SENT', ?)
            """,
            (
                claim_id,
                timestamp,
                STATUS_PUBLIC_MESSAGES["DOCS_PENDING"],
            ),
        )
    elif action == AUTO_CLOSED:
        auto_close_claim(connection, claim_id, timestamp)
        queue_notification(
            connection,
            claim_id,
            "AUTO_CLOSED",
            "customer",
            {"claim_id": claim_id},
            timestamp,
        )
        connection.execute(
            """
            INSERT INTO claim_events (
                claim_id, occurred_at, actor, event_type, from_status, to_status,
                public_message
            ) VALUES (?, ?, 'system', 'STATUS_CHANGED', 'DOCS_PENDING', 'AUTO_CLOSED', ?)
            """,
            (claim_id, timestamp, STATUS_PUBLIC_MESSAGES["AUTO_CLOSED"]),
        )
    else:  # SLA_BREACH never reaches the customer.
        queue_notification(
            connection,
            claim_id,
            "SLA_BREACH",
            "ops_lead",
            {"claim_id": claim_id, "status": "in review past 48 hours"},
            timestamp,
        )
        connection.execute(
            """
            INSERT INTO claim_events (
                claim_id, occurred_at, actor, event_type, internal_note
            ) VALUES (?, ?, 'system', 'SLA_BREACH', ?)
            """,
            (
                claim_id,
                timestamp,
                "The claim has been in review for more than 48 hours.",
            ),
        )


def run_sla(connection: sqlite3.Connection, now: datetime) -> list[dict]:
    """Apply every due B5 action as of ``now`` and report what was done."""

    now = now.replace(microsecond=0, tzinfo=None)
    due: list[tuple[str, str]] = []
    for row in sla_candidates(connection, SLA_STATUSES):
        action = sla_action(
            row["status"],
            row["reminders_sent"],
            row["status_updated_at"],
            row["last_reminder_at"],
            now,
        )
        if action is None:
            continue
        # A breach that was already reported for this review stint stays reported.
        if action == SLA_BREACH and has_notification_since(
            connection, row["claim_id"], "SLA_BREACH", row["status_updated_at"]
        ):
            continue
        due.append((row["claim_id"], action))

    with transaction(connection):
        for claim_id, action in due:
            _apply(connection, claim_id, action, now)

    return [{"claim_id": claim_id, "action": action} for claim_id, action in due]
