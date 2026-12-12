"""Ops detail and review updates, including audit visibility."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_ops_detail_exposes_the_full_record(client: TestClient) -> None:
    response = client.get("/api/ops/claims/CL-0113")

    assert response.status_code == 200
    body = response.json()
    assert body["policy"]["policy_no"] == "MP-1009"
    assert body["status"] == "DOCS_PENDING"
    assert body["documents"]
    assert body["estimate_lines"][0]["amount_inr"] > 0
    assert body["timeline"]
    assert body["declarations"]["cause"] == "collision"


def test_status_change_creates_public_and_internal_audit_trail(
    verified_client: TestClient,
) -> None:
    verified_client.post(
        "/api/customer/policy-lookup",
        json={"policy_no": "MP-1001", "registration": "KA-01-AB-1234"},
    )
    created = verified_client.post(
        "/api/claims",
        json={
            "policy_no": None,
            "garage_id": "G-01",
            "claim_type": "accident",
            "incident_date": "2026-12-04",
            "description": "Rear bumper and boot lid damaged in traffic.",
        },
    ).json()
    claim_id = created["claim_id"]

    update = verified_client.patch(
        f"/api/ops/claims/{claim_id}",
        json={
            "status": "MANUAL_REVIEW",
            "next_action_owner": "ops",
            "next_action_type": "review_claim",
            "next_action_text": "Review the boot lid photo.",
            "public_message": "We are reviewing the damage evidence.",
            "internal_note": "The current photo only shows the side panel.",
        },
    )

    assert update.status_code == 200, update.text
    ops_body = update.json()
    assert ops_body["status"] == "MANUAL_REVIEW"
    assert ops_body["next_action"]["type"] == "review_claim"
    latest = ops_body["timeline"][-1]
    assert latest["event_type"] == "STATUS_CHANGED"
    assert latest["internal_note"] == "The current photo only shows the side panel."

    customer_body = verified_client.get(f"/api/customer/claims/{claim_id}").json()
    assert customer_body["status"] == "MANUAL_REVIEW"
    # The customer sees the review state, never the reviewer's instructions.
    assert customer_body["next_action"]["text"] == (
        "The claims team is reviewing your claim. No action is needed from you."
    )
    customer_latest = customer_body["timeline"][-1]
    assert customer_latest["public_message"] == "We are reviewing the damage evidence."
    assert customer_latest["internal_note"] is None


def test_note_only_update_creates_an_event(client: TestClient) -> None:
    before = client.get("/api/ops/claims/CL-0115").json()["timeline"]
    response = client.patch(
        "/api/ops/claims/CL-0115",
        json={"internal_note": "Called the customer; documents promised tomorrow."},
    )

    assert response.status_code == 200
    after = response.json()["timeline"]
    assert len(after) == len(before) + 1
    assert after[-1]["event_type"] == "INTERNAL_NOTE"
    assert after[-1]["public_message"] is None


def test_public_message_alone_is_an_event(client: TestClient) -> None:
    response = client.patch(
        "/api/ops/claims/CL-0115",
        json={"public_message": "An assessor will call you today."},
    )

    assert response.status_code == 200
    assert response.json()["timeline"][-1]["event_type"] == "MESSAGE_ADDED"


def test_empty_or_unknown_updates_are_rejected(client: TestClient) -> None:
    assert client.patch("/api/ops/claims/CL-0115", json={}).status_code == 422
    assert (
        client.patch("/api/ops/claims/CL-0115", json={"status": "NOT_A_STATUS"}).status_code == 422
    )
    assert (
        client.patch("/api/ops/claims/CL-0101", json={"next_action_text": "Review it"}).status_code
        == 422
    )
    assert client.patch("/api/ops/claims/CL-9999", json={"status": "SETTLED"}).status_code == 404


def test_status_change_requires_a_real_change(client: TestClient) -> None:
    response = client.patch("/api/ops/claims/CL-0115", json={"status": "MANUAL_REVIEW"})

    assert response.status_code == 422
    assert "Nothing to update" in response.json()["detail"]


def test_reset_invalidates_customer_sessions(client: TestClient) -> None:
    client.post(
        "/api/customer/policy-lookup",
        json={"policy_no": "MP-1001", "registration": "KA-01-AB-1234"},
    )
    assert client.get("/api/customer/claims").status_code == 200

    client.post("/api/admin/reset", json={})

    assert client.get("/api/customer/claims").status_code == 401
