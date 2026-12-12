"""Seed import, queue reads and reset behaviour."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_seed_queue_holds_all_thirteen_claims(client: TestClient) -> None:
    response = client.get("/api/ops/claims")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 13
    assert len(body["items"]) == 13
    assert body["counts_by_status"] == {
        "SETTLED": 4,
        "FAST_TRACK_APPROVED": 2,
        "REJECTED": 1,
        "DOCS_PENDING": 4,
        "MANUAL_REVIEW": 1,
        "SENIOR_REVIEW": 1,
    }


def test_queue_is_oldest_first_by_default(client: TestClient) -> None:
    items = client.get("/api/ops/claims").json()["items"]
    submitted = [item["submitted_at"] for item in items]

    assert submitted == sorted(submitted)


def test_queue_filters_and_search(client: TestClient) -> None:
    by_status = client.get("/api/ops/claims", params={"status": "DOCS_PENDING"}).json()
    assert by_status["total"] == 4
    assert {item["status"] for item in by_status["items"]} == {"DOCS_PENDING"}

    by_type = client.get("/api/ops/claims", params={"claim_type": "theft"}).json()
    assert {item["claim_id"] for item in by_type["items"]} == {"CL-0116"}

    searched = client.get("/api/ops/claims", params={"q": "MP-1008"}).json()
    assert searched["total"] == 2
    assert all(item["policy_no"] == "MP-1008" for item in searched["items"])

    reg_searched = client.get("/api/ops/claims", params={"q": "KA-03-LM-4321"}).json()
    assert {item["claim_id"] for item in reg_searched["items"]} == {"CL-0104", "CL-0116"}


def test_reset_restores_seed_and_removes_new_claims(client: TestClient) -> None:
    created = client.post(
        "/api/claims",
        json={
            "policy_no": "MP-1001",
            "garage_id": "G-01",
            "claim_type": "accident",
            "incident_date": "2026-12-01",
            "description": "Bumper scrape in a car park.",
            "estimate": [{"item": "Bumper", "part_type": "plastic", "amount_inr": 5000}],
        },
    )
    assert created.status_code == 201
    assert client.get("/api/ops/claims").json()["total"] == 14

    reset = client.post("/api/admin/reset", json={})
    assert reset.status_code == 200
    assert reset.json() == {"ok": True}
    assert client.get("/api/ops/claims").json()["total"] == 13
    assert client.get("/api/ops/claims/CL-0201").status_code == 404


def test_data_survives_a_new_app_instance(settings, tmp_path) -> None:
    from fastapi.testclient import TestClient

    from app.main import create_app

    with TestClient(create_app(settings)) as first:
        created = first.post(
            "/api/claims",
            json={
                "policy_no": "MP-1003",
                "garage_id": "G-04",
                "claim_type": "glass",
                "incident_date": "2026-12-05",
                "description": "Windshield cracked on the highway.",
            },
        )
        claim_id = created.json()["claim_id"]

    with TestClient(create_app(settings)) as second:
        assert second.get(f"/api/ops/claims/{claim_id}").status_code == 200
        assert second.get("/api/ops/claims").json()["total"] == 14
