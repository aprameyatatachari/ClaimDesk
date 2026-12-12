"""The B5 SLA job: reminder, auto-close and breach boundaries."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from fastapi.testclient import TestClient

from app.features.automation.sla import sla_action

NOW = datetime(2026, 12, 12, 18, 0, 0)


def set_claim(database: Path, claim_id: str, **fields: object) -> None:
    """Overwrite claim columns directly so tests can stage SLA scenarios."""

    assignments = ", ".join(f"{column} = ?" for column in fields)
    connection = sqlite3.connect(database)
    try:
        connection.execute(
            f"UPDATE claims SET {assignments} WHERE claim_id = ?",
            (*fields.values(), claim_id),
        )
        connection.commit()
    finally:
        connection.close()


def outbox_rows(client: TestClient, settings, claim_id: str) -> list[tuple[str, str]]:  # noqa: ANN001
    connection = sqlite3.connect(settings.db_path)
    try:
        return connection.execute(
            "SELECT template, recipient FROM notification_outbox WHERE claim_id = ? "
            "ORDER BY notification_id",
            (claim_id,),
        ).fetchall()
    finally:
        connection.close()


def customer_view(client: TestClient, settings, claim_id: str) -> dict:  # noqa: ANN001
    """Read a claim through the customer API by starting that policy's session."""

    connection = sqlite3.connect(settings.db_path)
    try:
        policy_no, registration = connection.execute(
            """
            SELECT p.policy_no, p.reg_no FROM claims c
            JOIN policies p ON p.policy_id = c.policy_id WHERE c.claim_id = ?
            """,
            (claim_id,),
        ).fetchone()
    finally:
        connection.close()
    lookup = client.post(
        "/api/customer/policy-lookup", json={"policy_no": policy_no, "registration": registration}
    )
    assert lookup.status_code == 200, lookup.text
    return client.get(f"/api/customer/claims/{claim_id}").json()


def test_sla_action_boundaries_match_the_playbook() -> None:
    def docs_due(reminders_sent: int, last_reminder_at: str | None) -> str | None:
        return sla_action(
            status="DOCS_PENDING",
            status_updated_at="2026-12-01T10:00:00",
            reminders_sent=reminders_sent,
            last_reminder_at=last_reminder_at,
            now=NOW,
        )

    def docs_closable(status_updated_at: str) -> str | None:
        return sla_action(
            status="DOCS_PENDING",
            status_updated_at=status_updated_at,
            reminders_sent=3,
            last_reminder_at="2026-11-25T10:00:00",
            now=NOW,
        )

    def review_due(status: str, status_updated_at: str) -> str | None:
        return sla_action(
            status=status,
            status_updated_at=status_updated_at,
            reminders_sent=0,
            last_reminder_at=None,
            now=NOW,
        )

    # S1: at least 72 hours since the last reminder, fewer than 3 sent.
    assert docs_due(0, None) == "REMINDER_SENT"
    assert docs_due(0, "2026-12-09T18:00:00") == "REMINDER_SENT"
    assert docs_due(0, "2026-12-09T18:00:01") is None
    # S1 stops after 3 reminders.
    assert docs_due(3, None) is None
    # S2: 3 sent and at least 15 days since the status change.
    assert docs_closable("2026-11-27T18:00:00") == "AUTO_CLOSED"
    assert docs_closable("2026-11-27T18:00:01") is None

    # S3: strictly more than 48 hours in review.
    assert review_due("MANUAL_REVIEW", "2026-12-10T18:00:00") is None
    assert review_due("MANUAL_REVIEW", "2026-12-10T17:59:59") == "SLA_BREACH"
    # Only review statuses can breach.
    assert review_due("SETTLED", "2026-12-10T18:00:00") is None


def test_run_sla_acts_on_the_seed_claims(client: TestClient) -> None:
    client.post("/api/admin/reset", json={})

    response = client.post("/api/admin/run-sla", json={"now": "2026-12-12T18:00:00"})

    assert response.status_code == 200, response.text
    assert response.json() == {
        "actions": [
            {"claim_id": "CL-0111", "action": "REMINDER_SENT"},
            {"claim_id": "CL-0113", "action": "AUTO_CLOSED"},
            {"claim_id": "CL-0115", "action": "SLA_BREACH"},
        ]
    }


def test_run_sla_is_quiet_before_any_deadline(client: TestClient) -> None:
    client.post("/api/admin/reset", json={})

    # CL-0113 becomes closable on 5 Dec; every other seed deadline is later.
    response = client.post("/api/admin/run-sla", json={"now": "2026-12-05T09:00:00"})

    assert response.json() == {"actions": []}


def test_repeated_runs_do_not_repeat_actions(client: TestClient) -> None:
    client.post("/api/admin/reset", json={})
    client.post("/api/admin/run-sla", json={"now": "2026-12-12T18:00:00"})

    again = client.post("/api/admin/run-sla", json={"now": "2026-12-12T19:00:00"}).json()

    assert again == {"actions": []}


def test_reminder_updates_the_claim_and_notifies_the_customer(client: TestClient, settings) -> None:  # noqa: ANN001
    client.post("/api/admin/reset", json={})

    client.post("/api/admin/run-sla", json={"now": "2026-12-12T18:00:00"})

    assert client.get("/api/ops/claims/CL-0111").json()["status"] == "DOCS_PENDING"
    connection = sqlite3.connect(settings.db_path)
    try:
        reminders_sent, last_reminder_at = connection.execute(
            "SELECT reminders_sent, last_reminder_at FROM claims WHERE claim_id = 'CL-0111'"
        ).fetchone()
    finally:
        connection.close()
    assert reminders_sent == 2
    assert last_reminder_at == "2026-12-12T18:00:00"
    assert ("REMINDER", "customer") in outbox_rows(client, settings, "CL-0111")
    timeline = customer_view(client, settings, "CL-0111")["timeline"]
    assert any(event["event_type"] == "REMINDER_SENT" for event in timeline)


def test_auto_close_closes_the_claim_and_clears_the_action(client: TestClient, settings) -> None:  # noqa: ANN001
    client.post("/api/admin/reset", json={})

    client.post("/api/admin/run-sla", json={"now": "2026-12-12T18:00:00"})

    detail = client.get("/api/ops/claims/CL-0113").json()
    assert detail["status"] == "AUTO_CLOSED"
    assert detail["next_action"] == {"owner": None, "type": None, "text": None}
    assert ("AUTO_CLOSED", "customer") in outbox_rows(client, settings, "CL-0113")
    timeline = customer_view(client, settings, "CL-0113")["timeline"]
    assert timeline[-1]["event_type"] == "STATUS_CHANGED"
    assert timeline[-1]["to_status"] == "AUTO_CLOSED"


def test_sla_breach_warns_ops_without_telling_the_customer(client: TestClient, settings) -> None:  # noqa: ANN001
    client.post("/api/admin/reset", json={})

    client.post("/api/admin/run-sla", json={"now": "2026-12-12T18:00:00"})

    detail = client.get("/api/ops/claims/CL-0115").json()
    assert detail["status"] == "MANUAL_REVIEW"
    assert ("SLA_BREACH", "ops_lead") in outbox_rows(client, settings, "CL-0115")
    ops_timeline = detail["timeline"]
    assert any(event["event_type"] == "SLA_BREACH" for event in ops_timeline)
    customer_timeline = customer_view(client, settings, "CL-0115")["timeline"]
    assert not any(event["event_type"] == "SLA_BREACH" for event in customer_timeline)


def test_breach_fires_again_only_after_a_new_review_stint(client: TestClient, settings) -> None:  # noqa: ANN001
    client.post("/api/admin/reset", json={})
    client.post("/api/admin/run-sla", json={"now": "2026-12-12T18:00:00"})
    # A human picks the claim up, which restarts the review clock.
    set_claim(settings.db_path, "CL-0115", status_updated_at="2026-12-13T10:00:00")

    before = client.post("/api/admin/run-sla", json={"now": "2026-12-13T11:00:00"}).json()
    # The claim goes back to review and ages past 48 hours again.
    set_claim(settings.db_path, "CL-0115", status_updated_at="2026-12-13T00:00:00")
    after = client.post("/api/admin/run-sla", json={"now": "2026-12-15T12:00:00"}).json()

    assert before == {"actions": []}
    assert {"claim_id": "CL-0115", "action": "SLA_BREACH"} in after["actions"]


def test_run_sla_reminds_a_newly_filed_claim_after_three_days(client: TestClient) -> None:
    client.post("/api/admin/reset", json={})
    created = client.post(
        "/api/claims",
        json={
            "policy_no": "MP-1006",
            "garage_id": "G-01",
            "claim_type": "accident",
            "incident_date": "2026-12-01",
            "description": "Bumper damage in a car park.",
            "declarations": {
                "driver_had_valid_licence": True,
                "alcohol_involved": False,
                "commercial_use": False,
                "cause": "collision",
            },
            "documents_submitted": ["RC", "DRIVING_LICENCE"],
            "estimate": [{"item": "Bumper", "part_type": "plastic", "amount_inr": 6000}],
        },
    ).json()
    assert created["status"] == "DOCS_PENDING"

    response = client.post("/api/admin/run-sla", json={"now": "2026-12-15T19:00:00"})

    assert {"claim_id": created["claim_id"], "action": "REMINDER_SENT"} in response.json()[
        "actions"
    ]
    assert client.get(f"/api/ops/claims/{created['claim_id']}").json()["status"] == "DOCS_PENDING"


def test_run_sla_defaults_to_the_current_time(client: TestClient) -> None:
    client.post("/api/admin/reset", json={})

    response = client.post("/api/admin/run-sla", json={})

    assert response.status_code == 200
    assert isinstance(response.json()["actions"], list)
