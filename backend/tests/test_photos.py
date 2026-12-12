"""Photo upload validation, storage and scoped serving."""

from __future__ import annotations

from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image


def png_bytes() -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (16, 16), "red").save(buffer, format="PNG")
    return buffer.getvalue()


def create_claim(client: TestClient, policy_no: str = "MP-1001") -> str:
    response = client.post(
        "/api/claims",
        json={
            "policy_no": policy_no,
            "garage_id": "G-01",
            "claim_type": "accident",
            "incident_date": "2026-12-02",
            "description": "Rear bumper cracked in a parking lot.",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["claim_id"]


def test_upload_stores_photo_derives_document_and_returns_action(
    verified_client: TestClient,
) -> None:
    claim_id = create_claim(verified_client, policy_no=None)
    image = png_bytes()

    response = verified_client.post(
        f"/api/customer/claims/{claim_id}/photos",
        files=[("files", ("rear-bumper.png", image, "image/png"))],
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert len(body["photos"]) == 1
    assert body["photos"][0]["media_type"] == "image/png"
    assert body["status"] == "DOCS_PENDING"
    assert body["next_action"]["owner"] == "customer"
    assert body["next_action"]["type"] == "provide_documents"
    assert "Registration certificate" in body["next_action"]["text"]

    detail = verified_client.get(f"/api/customer/claims/{claim_id}").json()
    photo_document = next(
        document for document in detail["documents"] if document["document_type"] == "PHOTOS"
    )
    assert photo_document["submitted"] is True
    assert photo_document["source"] == "derived"
    assert any(event["event_type"] == "PHOTOS_UPLOADED" for event in detail["timeline"])


def test_photo_upload_completes_documents_and_hands_back_to_ops(
    verified_client: TestClient,
) -> None:
    created = verified_client.post(
        "/api/claims",
        json={
            "policy_no": None,
            "garage_id": "G-01",
            "claim_type": "accident",
            "incident_date": "2026-12-02",
            "description": "Rear bumper cracked in a parking lot.",
            "documents_submitted": ["RC", "DRIVING_LICENCE", "REPAIR_ESTIMATE"],
            "estimate": [{"item": "Rear bumper", "part_type": "plastic", "amount_inr": 5000}],
        },
    ).json()
    assert created["status"] == "DOCS_PENDING"
    assert created["missing_documents"] == ["PHOTOS"]

    response = verified_client.post(
        f"/api/customer/claims/{created['claim_id']}/photos",
        files=[("files", ("rear-bumper.png", png_bytes(), "image/png"))],
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "MANUAL_REVIEW"
    assert body["next_action"]["owner"] == "ops"
    assert body["next_action"]["type"] == "review_claim"


def test_customer_and_ops_can_both_read_stored_bytes(
    verified_client: TestClient,
) -> None:
    claim_id = create_claim(verified_client, policy_no=None)
    image = png_bytes()
    uploaded = verified_client.post(
        f"/api/customer/claims/{claim_id}/photos",
        files=[("files", ("bumper.png", image, "image/png"))],
    ).json()
    photo_id = uploaded["photos"][0]["photo_id"]

    customer_photo = verified_client.get(f"/api/customer/claims/{claim_id}/photos/{photo_id}")
    assert customer_photo.status_code == 200
    assert customer_photo.content == image
    assert customer_photo.headers["content-type"] == "image/png"
    assert customer_photo.headers["x-content-type-options"] == "nosniff"

    ops_photo = verified_client.get(f"/api/ops/claims/{claim_id}/photos/{photo_id}")
    assert ops_photo.status_code == 200
    assert ops_photo.content == image


def test_photos_are_not_visible_from_another_policy_session(
    client: TestClient,
) -> None:
    client.post(
        "/api/customer/policy-lookup",
        json={"policy_no": "MP-1001", "registration": "KA-01-AB-1234"},
    )
    claim_id = create_claim(client, policy_no=None)
    photo_id = client.post(
        f"/api/customer/claims/{claim_id}/photos",
        files=[("files", ("bumper.png", png_bytes(), "image/png"))],
    ).json()["photos"][0]["photo_id"]

    client.post(
        "/api/customer/policy-lookup",
        json={"policy_no": "MP-1002", "registration": "MH-12-CD-5678"},
    )

    assert client.get(f"/api/customer/claims/{claim_id}").status_code == 404
    assert client.get(f"/api/customer/claims/{claim_id}/photos/{photo_id}").status_code == 404


def test_non_image_upload_is_rejected(verified_client: TestClient) -> None:
    claim_id = create_claim(verified_client, policy_no=None)

    response = verified_client.post(
        f"/api/customer/claims/{claim_id}/photos",
        files=[("files", ("notes.txt", b"not an image", "text/plain"))],
    )

    assert response.status_code == 422
    assert verified_client.get(f"/api/customer/claims/{claim_id}").json()["photos"] == []


def test_gif_is_rejected_even_though_pillow_can_decode_it(
    verified_client: TestClient,
) -> None:
    claim_id = create_claim(verified_client, policy_no=None)
    buffer = BytesIO()
    Image.new("RGB", (8, 8), "blue").save(buffer, format="GIF")

    response = verified_client.post(
        f"/api/customer/claims/{claim_id}/photos",
        files=[("files", ("damage.gif", buffer.getvalue(), "image/gif"))],
    )

    assert response.status_code == 422


def test_oversize_upload_is_rejected_with_413(tmp_path) -> None:
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import build_settings

    settings = build_settings(tmp_path / "small.db", max_upload_bytes=10)
    with TestClient(create_app(settings)) as client:
        client.post(
            "/api/customer/policy-lookup",
            json={"policy_no": "MP-1001", "registration": "KA-01-AB-1234"},
        )
        claim_id = create_claim(client)
        response = client.post(
            f"/api/customer/claims/{claim_id}/photos",
            files=[("files", ("big.png", png_bytes(), "image/png"))],
        )

    assert response.status_code == 413


def test_per_claim_photo_cap_is_enforced(tmp_path) -> None:
    from fastapi.testclient import TestClient

    from app.main import create_app
    from tests.conftest import build_settings

    settings = build_settings(tmp_path / "cap.db", max_photos_per_claim=1)
    with TestClient(create_app(settings)) as client:
        client.post(
            "/api/customer/policy-lookup",
            json={"policy_no": "MP-1001", "registration": "KA-01-AB-1234"},
        )
        claim_id = create_claim(client)
        response = client.post(
            f"/api/customer/claims/{claim_id}/photos",
            files=[
                ("files", ("one.png", png_bytes(), "image/png")),
                ("files", ("two.png", png_bytes(), "image/png")),
            ],
        )

    assert response.status_code == 422
    assert "at most 1" in response.json()["detail"]


def test_upload_requires_a_session(client: TestClient) -> None:
    response = client.post(
        "/api/customer/claims/CL-0112/photos",
        files=[("files", ("bumper.png", png_bytes(), "image/png"))],
    )

    assert response.status_code == 401
