"""Customer NCB decisions and document uploads, including the re-triage."""

from __future__ import annotations

import sqlite3
from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image


def png_bytes() -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (16, 16), "red").save(buffer, format="PNG")
    return buffer.getvalue()


def outbox_rows(settings, claim_id: str) -> list[tuple[str, str]]:  # noqa: ANN001
    connection = sqlite3.connect(settings.db_path)
    try:
        return connection.execute(
            "SELECT template, recipient FROM notification_outbox WHERE claim_id = ? "
            "ORDER BY notification_id",
            (claim_id,),
        ).fetchall()
    finally:
        connection.close()


def file_r6_claim(client: TestClient) -> dict:
    """File the smallest clean accident claim on MP-1001, which triggers R6.

    MP-1001 has a zero-dep add-on, an NCB at stake of 20% x 14,000 = 2,800 and
    a network garage, so a 3,500 rupee estimate pays 2,500 - below the NCB.
    """

    return _file_claim(client, "RC", "DRIVING_LICENCE", "REPAIR_ESTIMATE", "PHOTOS")


def file_r6_claim_with_date(client: TestClient, incident_date: str) -> dict:
    """File an R6 claim on another date, away from duplicate windows."""

    return _file_claim(
        client, "RC", "DRIVING_LICENCE", "REPAIR_ESTIMATE", "PHOTOS", incident_date=incident_date
    )


def _file_claim(
    client: TestClient, *documents: str, amount_inr: int = 3500, incident_date: str = "2026-11-20"
) -> dict:
    """File one small, promptly reported MP-1001 accident claim."""

    response = client.post(
        "/api/claims",
        json={
            "policy_no": None,
            "garage_id": "G-01",
            "claim_type": "accident",
            "incident_date": incident_date,
            "reported_at": incident_date + "T18:00:00",
            "description": "Side mirror clipped in a parking bay.",
            "declarations": {
                "driver_had_valid_licence": True,
                "alcohol_involved": False,
                "commercial_use": False,
                "cause": "collision",
            },
            "documents_submitted": list(documents),
            "estimate": [{"item": "Side mirror", "part_type": "plastic", "amount_inr": amount_inr}],
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def upload_document(client: TestClient, claim_id: str, document_type: str) -> object:
    """Post one document file and return the response."""

    return client.post(
        f"/api/customer/claims/{claim_id}/documents",
        data={"document_type": document_type},
        files={"file": ("upload.png", png_bytes(), "image/png")},
    )


def test_r6_filing_asks_the_customer_to_decide(verified_client: TestClient, settings) -> None:  # noqa: ANN001
    created = file_r6_claim(verified_client)

    assert created["status"] == "CUSTOMER_CONFIRMATION_PENDING"
    assert created["estimated_payable_inr"] == 2500
    assert created["next_action"]["owner"] == "customer"
    assert created["next_action"]["type"] == "confirm_ncb"

    detail = verified_client.get(f"/api/customer/claims/{created['claim_id']}").json()
    assert detail["ncb_decision"] is None
    ops = verified_client.get(f"/api/ops/claims/{created['claim_id']}").json()
    assert ops["ncb_at_stake_inr"] == 2800
    assert ops["decision_rule"] == "R6"
    assert ("NCB_ADVISORY", "customer") in outbox_rows(settings, created["claim_id"])


def test_proceed_moves_the_claim_to_manual_review(verified_client: TestClient) -> None:
    claim_id = file_r6_claim(verified_client)["claim_id"]

    response = verified_client.post(
        f"/api/customer/claims/{claim_id}/decision", json={"decision": "proceed"}
    )

    assert response.status_code == 200, response.text
    detail = response.json()
    assert detail["status"] == "MANUAL_REVIEW"
    assert detail["ncb_decision"] == "proceed"
    assert detail["next_action"]["owner"] == "ops"
    timeline = detail["timeline"]
    assert timeline[-1]["event_type"] == "STATUS_CHANGED"
    assert timeline[-1]["to_status"] == "MANUAL_REVIEW"
    assert "claims team" in timeline[-1]["public_message"]

    again = verified_client.post(
        f"/api/customer/claims/{claim_id}/decision", json={"decision": "proceed"}
    )
    assert again.status_code == 409, again.text


def test_withdraw_closes_the_claim_without_touching_the_ncb(verified_client: TestClient) -> None:
    claim_id = file_r6_claim(verified_client)["claim_id"]

    response = verified_client.post(
        f"/api/customer/claims/{claim_id}/decision", json={"decision": "withdraw"}
    )

    assert response.status_code == 200, response.text
    detail = response.json()
    assert detail["status"] == "AUTO_CLOSED"
    assert detail["ncb_decision"] == "withdraw"
    assert detail["next_action"] == {"owner": None, "type": None, "text": None}
    assert "no-claim bonus is unaffected" in detail["timeline"][-1]["public_message"]

    ops = verified_client.get(f"/api/ops/claims/{claim_id}").json()
    assert ops["status"] == "AUTO_CLOSED"
    assert ops["ncb_decision"] == "withdraw"


def test_decision_requires_a_session_and_an_existing_claim(client: TestClient) -> None:
    assert (
        client.post(
            "/api/customer/claims/CL-0001/decision", json={"decision": "proceed"}
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/customer/claims/CL-9999/decision", json={"decision": "withdraw"}
        ).status_code
        == 401
    )


def test_decision_rejects_a_foreign_claim(client: TestClient) -> None:
    # File through the contract path (no session), then verify another policy.
    created = client.post(
        "/api/claims",
        json={
            "policy_no": "MP-1006",
            "garage_id": "G-01",
            "claim_type": "accident",
            "incident_date": "2026-12-01",
            "description": "Bumper damage.",
            "declarations": {
                "driver_had_valid_licence": True,
                "alcohol_involved": False,
                "commercial_use": False,
                "cause": "collision",
            },
            "documents_submitted": ["RC", "DRIVING_LICENCE", "REPAIR_ESTIMATE", "PHOTOS"],
            "estimate": [{"item": "Bumper", "part_type": "plastic", "amount_inr": 6000}],
        },
    )
    assert created.status_code == 201, created.text
    claim_id = created.json()["claim_id"]

    lookup = client.post(
        "/api/customer/policy-lookup",
        json={"policy_no": "MP-1001", "registration": "KA 01 AB 1234"},
    )
    assert lookup.status_code == 200, lookup.text

    response = client.post(
        f"/api/customer/claims/{claim_id}/decision", json={"decision": "proceed"}
    )
    assert response.status_code == 404, response.text


def test_document_upload_retriages_into_the_ncb_decision(
    verified_client: TestClient,
    settings,  # noqa: ANN001
) -> None:
    created = _file_claim(verified_client, "RC", "DRIVING_LICENCE", "PHOTOS")
    claim_id = created["claim_id"]
    assert created["status"] == "DOCS_PENDING"
    assert outbox_rows(settings, claim_id).count(("ACK", "customer")) == 1

    response = upload_document(verified_client, claim_id, "REPAIR_ESTIMATE")

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "CUSTOMER_CONFIRMATION_PENDING"
    assert body["missing_documents"] == []
    assert body["next_action"]["type"] == "confirm_ncb"
    uploaded = body["uploaded_documents"]
    assert [document["document_type"] for document in uploaded] == ["REPAIR_ESTIMATE"]
    assert uploaded[0]["filename"] == "upload.png"

    rows = outbox_rows(settings, claim_id)
    assert rows.count(("ACK", "customer")) == 1  # the filing ACK is not repeated
    assert rows.count(("DOCS_MISSING", "customer")) == 1
    assert rows.count(("NCB_ADVISORY", "customer")) == 1

    served = verified_client.get(uploaded[0]["url"])
    assert served.status_code == 200
    assert served.headers["content-type"] == "image/png"


def test_document_upload_completing_docs_can_fast_track(verified_client: TestClient) -> None:
    created = _file_claim(verified_client, "RC", "DRIVING_LICENCE", "PHOTOS", amount_inr=5000)
    assert created["status"] == "DOCS_PENDING"

    response = upload_document(verified_client, created["claim_id"], "repair_estimate")

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "FAST_TRACK_APPROVED"
    detail = verified_client.get(f"/api/customer/claims/{created['claim_id']}").json()
    assert detail["estimated_payable_inr"] == 4000
    assert detail["next_action"] == {"owner": None, "type": None, "text": None}


def test_document_upload_keeps_the_claim_pending_while_docs_are_short(
    verified_client: TestClient,
) -> None:
    created = _file_claim(verified_client, "DRIVING_LICENCE", "PHOTOS", amount_inr=5000)
    assert created["status"] == "DOCS_PENDING"

    response = upload_document(verified_client, created["claim_id"], "RC")

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "DOCS_PENDING"
    assert body["missing_documents"] == ["REPAIR_ESTIMATE"]
    assert "Repair estimate" in body["next_action"]["text"]


def test_document_upload_validations(verified_client: TestClient, settings) -> None:  # noqa: ANN001
    claim_id = _file_claim(verified_client, "RC", "DRIVING_LICENCE", "PHOTOS")["claim_id"]
    base = f"/api/customer/claims/{claim_id}/documents"

    wrong_type = verified_client.post(
        base, data={"document_type": "PHOTOS"}, files={"file": ("x.png", png_bytes(), "image/png")}
    )
    assert wrong_type.status_code == 422
    not_image = verified_client.post(
        base, data={"document_type": "RC"}, files={"file": ("x.txt", b"hello", "text/plain")}
    )
    assert not_image.status_code == 422
    too_large = verified_client.post(
        base,
        data={"document_type": "RC"},
        files={"file": ("big.png", b"\x00" * (settings.max_upload_bytes + 1), "image/png")},
    )
    assert too_large.status_code == 413

    # A withdrawn claim accepts no more evidence. A different incident date
    # keeps the duplicate flag out of the way.
    r6 = file_r6_claim_with_date(verified_client, "2026-10-05")
    verified_client.post(
        f"/api/customer/claims/{r6['claim_id']}/decision", json={"decision": "withdraw"}
    )
    closed = upload_document(verified_client, r6["claim_id"], "RC")
    assert closed.status_code == 409


def test_document_serving_is_scoped_to_the_policy(settings) -> None:  # noqa: ANN001
    from fastapi.testclient import TestClient as TestClient_

    with TestClient_(
        __import__("app.main", fromlist=["create_app"]).create_app(settings)
    ) as client:
        client.post(
            "/api/customer/policy-lookup",
            json={"policy_no": "MP-1001", "registration": "KA 01 AB 1234"},
        )
        created = _file_claim(client, "DRIVING_LICENCE", "PHOTOS", amount_inr=5000)
        upload = upload_document(client, created["claim_id"], "RC").json()
        url = upload["uploaded_documents"][0]["url"]

        assert client.get(url).status_code == 200

        # A different policy's session cannot read the file.
        client.post("/api/customer/logout")
        client.post(
            "/api/customer/policy-lookup",
            json={"policy_no": "MP-1006", "registration": "KA-03-LM-4321"},
        )
        assert client.get(url).status_code == 404
