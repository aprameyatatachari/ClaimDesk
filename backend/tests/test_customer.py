"""Customer verification, scoping, filing and tracking."""

from __future__ import annotations

from fastapi.testclient import TestClient


def claim_payload(**overrides: object) -> dict:
    payload: dict[str, object] = {
        "policy_no": "MP-1001",
        "garage_id": "G-01",
        "claim_type": "accident",
        "incident_date": "2026-12-01",
        "description": "Someone hit the rear bumper while the car was parked.",
        "declarations": {
            "driver_had_valid_licence": True,
            "alcohol_involved": False,
            "commercial_use": False,
            "cause": "collision",
        },
        "documents_submitted": ["RC", "DRIVING_LICENCE", "REPAIR_ESTIMATE"],
        "estimate": [
            {"item": "Rear bumper", "part_type": "plastic", "amount_inr": 7000},
            {"item": "Paint", "part_type": "paint", "amount_inr": 3000},
        ],
    }
    payload.update(overrides)
    return payload


def test_lookup_requires_both_policy_and_registration(client: TestClient) -> None:
    assert (
        client.post(
            "/api/customer/policy-lookup",
            json={"policy_no": "MP-1001", "registration": "KA-01-AB-9999"},
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/customer/policy-lookup",
            json={"policy_no": "MP-9999", "registration": "KA-01-AB-1234"},
        ).status_code
        == 404
    )


def test_lookup_normalizes_registration_and_sets_session(client: TestClient) -> None:
    response = client.post(
        "/api/customer/policy-lookup",
        json={"policy_no": "mp-1001", "registration": "ka 01 ab 1234"},
    )

    assert response.status_code == 200
    assert response.json()["policy"]["policy_no"] == "MP-1001"
    assert response.json()["policy"]["reg_no"] == "KA-01-AB-1234"
    assert "claimdesk_session" in response.cookies
    restored = client.get("/api/customer/session")
    assert restored.status_code == 200
    assert restored.json()["policy"]["make_model"] == "Hyundai i20"


def test_session_expiry_is_rejected(settings, tmp_path) -> None:
    import sqlite3
    from datetime import datetime, timedelta

    from app.main import create_app

    with TestClient(create_app(settings)) as client:
        client.post(
            "/api/customer/policy-lookup",
            json={"policy_no": "MP-1001", "registration": "KA-01-AB-1234"},
        )
        connection = sqlite3.connect(settings.db_path)
        past = (datetime.now() - timedelta(minutes=1)).isoformat()
        connection.execute("UPDATE customer_sessions SET expires_at = ?", (past,))
        connection.commit()
        connection.close()

        assert client.get("/api/customer/claims").status_code == 401


def test_customer_claim_reads_are_scoped_to_the_verified_policy(
    client: TestClient,
) -> None:
    client.post(
        "/api/customer/policy-lookup",
        json={"policy_no": "MP-1001", "registration": "KA-01-AB-1234"},
    )

    mine = client.get("/api/customer/claims")
    assert mine.status_code == 200
    assert [claim["claim_id"] for claim in mine.json()] == ["CL-0112"]

    assert client.get("/api/customer/claims/CL-0112").status_code == 200
    assert client.get("/api/customer/claims/CL-0101").status_code == 404


def test_filing_from_a_session_waits_for_missing_photos(
    verified_client: TestClient,
) -> None:
    response = verified_client.post(
        "/api/claims",
        json=claim_payload(policy_no=None, reported_at="2026-12-01T10:00:00"),
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["claim_id"] == "CL-0201"
    assert body["status"] == "DOCS_PENDING"
    assert body["flags"] == []
    assert body["estimated_payable_inr"] == 9000
    assert body["missing_documents"] == ["PHOTOS"]
    assert body["notifications"] == ["ACK", "DOCS_MISSING"]
    assert body["next_action"]["owner"] == "customer"
    assert body["next_action"]["type"] == "provide_documents"
    assert "Damage photos" in body["next_action"]["text"]
    assert body["garage"]["network"] is True

    detail = verified_client.get(f"/api/customer/claims/{body['claim_id']}").json()
    assert detail["garage_repair_estimate_inr"] == 10000
    assert detail["documents"][-1]["document_type"] == "PHOTOS"
    assert detail["documents"][-1]["submitted"] is False
    assert detail["timeline"][0]["event_type"] == "CLAIM_FILED"

    queue_ids = {row["claim_id"] for row in verified_client.get("/api/ops/claims").json()["items"]}
    assert body["claim_id"] in queue_ids


def test_filing_without_a_session_uses_the_official_contract_shape(
    client: TestClient,
) -> None:
    # The first practice claim from the supplied contract, kept literal so the
    # test does not depend on untracked kit files.
    practice = {
        "claim_id": "PC-1",
        "policy_no": "MP-1006",
        "claim_type": "accident",
        "incident_date": "2026-12-01",
        "reported_at": "2026-12-01T20:00:00",
        "garage_id": "G-01",
        "description": "Reversed into a pole; rear bumper cracked.",
        "declarations": {
            "driver_had_valid_licence": True,
            "alcohol_involved": False,
            "commercial_use": False,
            "cause": "collision",
        },
        "documents_submitted": ["RC", "DRIVING_LICENCE", "REPAIR_ESTIMATE", "PHOTOS"],
        "estimate": [
            {"item": "Rear bumper", "part_type": "plastic", "amount_inr": 7000},
            {"item": "Paint", "part_type": "paint", "amount_inr": 3000},
            {"item": "Labour", "part_type": "labour", "amount_inr": 2000},
        ],
    }

    response = client.post("/api/claims", json=practice)

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["claim_id"] == "PC-1"
    assert body["status"] == "FAST_TRACK_APPROVED"
    assert body["flags"] == []
    assert body["estimated_payable_inr"] == 6750
    assert body["missing_documents"] == []
    assert body["notifications"] == ["ACK", "APPROVED"]
    detail = client.get("/api/ops/claims/PC-1").json()
    assert detail["policy"]["policy_no"] == "MP-1006"
    assert detail["garage"]["garage_id"] == "G-01"
    assert detail["estimate_lines"][0]["amount_inr"] == 7000


def test_missing_documents_lists_every_required_document(client: TestClient) -> None:
    response = client.post(
        "/api/claims",
        json=claim_payload(documents_submitted=[], estimate=[]),
    )

    assert response.status_code == 201, response.text
    expected = ["RC", "DRIVING_LICENCE", "REPAIR_ESTIMATE", "PHOTOS"]
    assert response.json()["missing_documents"] == expected
    detail = client.get("/api/ops/claims/CL-0201").json()
    assert detail["missing_documents"] == expected
    assert "Driving licence" in response.json()["next_action"]["text"]


def test_a_supplied_claim_id_cannot_be_reused(client: TestClient) -> None:
    payload = claim_payload(claim_id="CL-0101")
    response = client.post("/api/claims", json=payload)

    assert response.status_code == 409


def test_policy_mismatch_with_an_open_session_is_rejected(
    verified_client: TestClient,
) -> None:
    response = verified_client.post("/api/claims", json=claim_payload(policy_no="MP-1002"))

    assert response.status_code == 409
    assert "session" in response.json()["detail"]


def test_unknown_garage_is_rejected(verified_client: TestClient) -> None:
    response = verified_client.post("/api/claims", json=claim_payload(garage_id="G-99"))

    assert response.status_code == 404


def test_claim_ids_advance_without_colliding(verified_client: TestClient) -> None:
    first = verified_client.post("/api/claims", json=claim_payload(policy_no=None)).json()
    second = verified_client.post("/api/claims", json=claim_payload(policy_no=None)).json()

    assert first["claim_id"] == "CL-0201"
    assert second["claim_id"] == "CL-0202"
