"""The Part C contract: practice claims must match the expected output."""

from __future__ import annotations

import json
import sqlite3

from fastapi.testclient import TestClient

DECLARATIONS = {
    "driver_had_valid_licence": True,
    "alcohol_involved": False,
    "commercial_use": False,
    "cause": "collision",
}


def claim(
    claim_id: str,
    policy_no: str,
    claim_type: str,
    incident_date: str,
    reported_at: str,
    garage_id: str,
    description: str,
    documents_submitted: list[str],
    estimate: list[dict[str, object]],
    declarations: dict[str, object] | None = None,
) -> dict[str, object]:
    return {
        "claim_id": claim_id,
        "policy_no": policy_no,
        "claim_type": claim_type,
        "incident_date": incident_date,
        "reported_at": reported_at,
        "garage_id": garage_id,
        "description": description,
        "declarations": declarations or DECLARATIONS,
        "documents_submitted": documents_submitted,
        "estimate": estimate,
    }


PRACTICE_CLAIMS = [
    claim(
        "PC-1",
        "MP-1006",
        "accident",
        "2026-12-01",
        "2026-12-01T20:00:00",
        "G-01",
        "Reversed into a pole; rear bumper cracked.",
        ["RC", "DRIVING_LICENCE", "REPAIR_ESTIMATE", "PHOTOS"],
        [
            {"item": "Rear bumper", "part_type": "plastic", "amount_inr": 7000},
            {"item": "Paint", "part_type": "paint", "amount_inr": 3000},
            {"item": "Labour", "part_type": "labour", "amount_inr": 2000},
        ],
    ),
    claim(
        "PC-2",
        "MP-1012",
        "accident",
        "2026-12-03",
        "2026-12-03T13:00:00",
        "G-11",
        "A bike hit the front right door.",
        ["RC", "DRIVING_LICENCE", "PHOTOS"],
        [
            {"item": "Front right door", "part_type": "metal", "amount_inr": 9000},
            {"item": "Paint", "part_type": "paint", "amount_inr": 3000},
            {"item": "Labour", "part_type": "labour", "amount_inr": 2500},
        ],
    ),
    claim(
        "PC-3",
        "MP-1003",
        "accident",
        "2026-11-01",
        "2026-11-12T10:30:00",
        "G-04",
        "Bumper damaged during Diwali traffic; reported late.",
        ["RC", "DRIVING_LICENCE", "REPAIR_ESTIMATE", "PHOTOS"],
        [
            {"item": "Front bumper", "part_type": "plastic", "amount_inr": 8000},
            {"item": "Labour", "part_type": "labour", "amount_inr": 2000},
        ],
    ),
    claim(
        "PC-4",
        "MP-1004",
        "accident",
        "2026-11-20",
        "2026-11-20T17:45:00",
        "G-05",
        "T-boned at a junction.",
        ["RC", "DRIVING_LICENCE", "REPAIR_ESTIMATE", "PHOTOS"],
        [
            {"item": "Front left door", "part_type": "metal", "amount_inr": 18000},
            {"item": "Fender", "part_type": "metal", "amount_inr": 9000},
            {"item": "Front bumper", "part_type": "plastic", "amount_inr": 8000},
            {"item": "Paint", "part_type": "paint", "amount_inr": 7000},
            {"item": "Labour", "part_type": "labour", "amount_inr": 6000},
        ],
    ),
    claim(
        "PC-5",
        "MP-1011",
        "theft",
        "2026-10-15",
        "2026-10-16T08:00:00",
        "G-10",
        "Car stolen from an office parking lot.",
        ["RC", "DRIVING_LICENCE", "FIR", "BOTH_KEYS"],
        [{"item": "Vehicle (theft)", "part_type": "total", "amount_inr": 400000}],
    ),
    claim(
        "PC-6",
        "MP-1001",
        "accident",
        "2026-11-28",
        "2026-11-28T11:00:00",
        "G-01",
        "Engine stopped and won't start; no collision.",
        ["RC", "DRIVING_LICENCE", "REPAIR_ESTIMATE", "PHOTOS"],
        [
            {"item": "Engine repair", "part_type": "metal", "amount_inr": 40000},
            {"item": "Labour", "part_type": "labour", "amount_inr": 8000},
        ],
        declarations={
            "driver_had_valid_licence": True,
            "alcohol_involved": False,
            "commercial_use": False,
            "cause": "mechanical_breakdown",
        },
    ),
    claim(
        "PC-7",
        "MP-1011",
        "glass",
        "2026-10-25",
        "2026-10-25T09:30:00",
        "G-10",
        "Small crack in the windshield from a stone.",
        ["RC", "PHOTOS", "REPAIR_ESTIMATE"],
        [
            {"item": "Windshield", "part_type": "glass", "amount_inr": 3500},
            {"item": "Labour", "part_type": "labour", "amount_inr": 800},
        ],
    ),
]

EXPECTED = {
    "PC-1": {
        "status": "FAST_TRACK_APPROVED",
        "flags": [],
        "estimated_payable_inr": 6750,
        "missing_documents": [],
        "notifications": ["ACK", "APPROVED"],
    },
    "PC-2": {
        "status": "DOCS_PENDING",
        "flags": [],
        "estimated_payable_inr": 11850,
        "missing_documents": ["REPAIR_ESTIMATE"],
        "notifications": ["ACK", "DOCS_MISSING"],
    },
    "PC-3": {
        "status": "MANUAL_REVIEW",
        "flags": ["LATE_INTIMATION"],
        "estimated_payable_inr": 9000,
        "missing_documents": [],
        "notifications": ["ACK"],
    },
    "PC-4": {
        "status": "MANUAL_REVIEW",
        "flags": [],
        "estimated_payable_inr": 34500,
        "missing_documents": [],
        "notifications": ["ACK"],
    },
    "PC-5": {
        "status": "SENIOR_REVIEW",
        "flags": ["HIGH_VALUE"],
        "estimated_payable_inr": 399000,
        "missing_documents": [],
        "notifications": ["ACK"],
    },
    "PC-6": {
        "status": "REJECT_RECOMMENDED",
        "flags": ["EXCLUSION"],
        "estimated_payable_inr": 0,
        "missing_documents": [],
        "notifications": ["ACK"],
    },
    "PC-7": {
        "status": "CUSTOMER_CONFIRMATION_PENDING",
        "flags": ["NCB_ADVISORY"],
        "estimated_payable_inr": 3300,
        "missing_documents": [],
        "notifications": ["ACK", "NCB_ADVISORY"],
    },
}


def test_practice_claims_match_the_contract(client: TestClient) -> None:
    for claim_data in PRACTICE_CLAIMS:
        claim_id = claim_data["claim_id"]
        reset = client.post("/api/admin/reset", json={})
        assert reset.status_code == 200

        response = client.post("/api/claims", json=claim_data)
        assert response.status_code == 201, response.text
        body = response.json()
        expected = EXPECTED[claim_id]

        for field, expected_value in expected.items():
            assert body[field] == expected_value, f"{claim_id} {field}"


def test_the_total_part_type_is_stored_for_a_theft_claim(client: TestClient) -> None:
    client.post("/api/admin/reset", json={})
    claim_data = next(item for item in PRACTICE_CLAIMS if item["claim_id"] == "PC-5")

    assert client.post("/api/claims", json=claim_data).status_code == 201
    detail = client.get("/api/ops/claims/PC-5").json()
    assert detail["estimate_lines"][0]["part_type"] == "total"
    assert detail["garage"] is None


def test_docs_missing_outbox_lists_each_missing_document(client: TestClient, settings) -> None:
    client.post("/api/admin/reset", json={})
    claim_data = next(item for item in PRACTICE_CLAIMS if item["claim_id"] == "PC-2")
    assert client.post("/api/claims", json=claim_data).status_code == 201

    connection = sqlite3.connect(settings.db_path)
    try:
        payload_json = connection.execute(
            """
            SELECT payload_json FROM notification_outbox
            WHERE claim_id = 'PC-2' AND template = 'DOCS_MISSING'
            """
        ).fetchone()[0]
    finally:
        connection.close()

    assert json.loads(payload_json)["missing_documents"] == ["REPAIR_ESTIMATE"]


def test_run_sla_answers_the_contract_shape(client: TestClient) -> None:
    client.post("/api/admin/reset", json={})

    response = client.post("/api/admin/run-sla", json={"now": "2026-12-12T18:00:00"})

    assert response.status_code == 200
    assert response.json() == {
        "actions": [
            {"claim_id": "CL-0111", "action": "REMINDER_SENT"},
            {"claim_id": "CL-0113", "action": "AUTO_CLOSED"},
            {"claim_id": "CL-0115", "action": "SLA_BREACH"},
        ]
    }


def test_reset_removes_contract_claims_and_outbox_rows(client: TestClient) -> None:
    client.post("/api/admin/reset", json={})
    claim_data = next(item for item in PRACTICE_CLAIMS if item["claim_id"] == "PC-2")
    client.post("/api/claims", json=claim_data)

    assert client.get("/api/ops/claims").json()["total"] == 14
    assert client.post("/api/admin/reset", json={}).status_code == 200
    assert client.get("/api/ops/claims").json()["total"] == 13
    assert client.get("/api/ops/claims/PC-2").status_code == 404
