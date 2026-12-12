"""Theft claims have no garage, and claim references expose a public status."""

from __future__ import annotations

from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image


def png_bytes() -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (16, 16), "red").save(buffer, format="PNG")
    return buffer.getvalue()


def theft_payload(**overrides: object) -> dict:
    payload: dict[str, object] = {
        "policy_no": "MP-1006",
        "claim_type": "theft",
        "incident_date": "2026-12-01",
        "description": "The car was taken from outside the house overnight.",
        "declarations": {
            "driver_had_valid_licence": True,
            "alcohol_involved": False,
            "commercial_use": False,
            "cause": "theft",
        },
        "documents_submitted": ["RC", "FIR", "BOTH_KEYS"],
        "estimate": [],
    }
    payload.update(overrides)
    return payload


def test_theft_claim_files_without_a_garage(client: TestClient) -> None:
    response = client.post("/api/claims", json=theft_payload())

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["claim_id"] == "CL-0201"
    assert body["garage"] is None
    assert "CCTV" in body["next_action"]["text"]

    detail = client.get("/api/ops/claims/CL-0201").json()
    assert detail["garage"] is None
    assert detail["claim_type"] == "theft"

    queue_row = next(
        row for row in client.get("/api/ops/claims").json()["items"] if row["claim_id"] == "CL-0201"
    )
    assert queue_row["garage_name"] is None


def test_theft_ignores_a_supplied_garage(client: TestClient) -> None:
    response = client.post("/api/claims", json=theft_payload(garage_id="G-01"))

    assert response.status_code == 201, response.text
    assert response.json()["garage"] is None


def test_theft_photo_upload_is_treated_as_evidence(client: TestClient) -> None:
    lookup = client.post(
        "/api/customer/policy-lookup",
        json={"policy_no": "MP-1006", "registration": "KA-03-LM-4321"},
    )
    assert lookup.status_code == 200, lookup.text
    claim_id = client.post("/api/claims", json=theft_payload()).json()["claim_id"]

    response = client.post(
        f"/api/customer/claims/{claim_id}/photos",
        files=[("files", ("cctv.png", png_bytes(), "image/png"))],
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "DOCS_PENDING"
    action = body["next_action"]
    assert action["type"] == "provide_documents"
    assert "Driving licence" in action["text"]
    assert "CCTV" in action["text"]


def test_non_theft_claim_still_requires_a_garage(client: TestClient) -> None:
    response = client.post(
        "/api/claims",
        json=theft_payload(claim_type="accident", garage_id=None),
    )

    assert response.status_code == 422


def test_seed_theft_claim_has_no_garage(client: TestClient) -> None:
    detail = client.get("/api/ops/claims/CL-0116").json()

    assert detail["claim_type"] == "theft"
    assert detail["garage"] is None


def test_public_status_needs_no_session_and_hides_personal_data(client: TestClient) -> None:
    response = client.get("/api/claims/CL-0101/status")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["claim_id"] == "CL-0101"
    assert body["status"] == "SETTLED"
    assert "garage" not in body
    assert "policy" not in body
    assert "description" not in body
    assert "photos" not in body
    assert body["timeline"]
    for event in body["timeline"]:
        assert "internal_note" not in event
        assert event["public_message"]


def test_public_status_rejects_an_unknown_reference(client: TestClient) -> None:
    assert client.get("/api/claims/CL-9999/status").status_code == 404


def test_public_status_never_shows_internal_notes(client: TestClient) -> None:
    client.patch(
        "/api/ops/claims/CL-0104",
        json={
            "internal_note": "Only the claims team should read this.",
            "public_message": "We have your keys and are completing the review.",
        },
    )

    response = client.get("/api/claims/CL-0104/status")

    assert response.status_code == 200
    assert "Only the claims team" not in response.text
    assert "completing the review" in response.text
