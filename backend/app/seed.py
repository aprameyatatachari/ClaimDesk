"""Seed import and restore for the synthetic SureDrive dataset."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.db import transaction
from app.domain import (
    CLAIM_FILED_PUBLIC_MESSAGE,
    DOCUMENT_TYPES,
    STATUS_PUBLIC_MESSAGES,
    STATUSES,
    status_label,
)
from app.normalization import normalize_registration

FIRST_SERVER_CLAIM_NUMBER = 201


class SeedError(RuntimeError):
    """Raised when a supplied JSON file cannot produce a complete seed."""


class VehicleSeed(BaseModel):
    model_config = ConfigDict(extra="ignore")

    make_model: str
    reg_no: str
    first_registration_date: str


class PolicySeed(BaseModel):
    model_config = ConfigDict(extra="ignore")

    policy_no: str
    holder_first_name: str
    city: str
    vehicle: VehicleSeed
    idv_inr: int
    start_date: str
    end_date: str
    zero_dep_addon: bool
    ncb_percent: int
    base_od_premium_inr: int


class GarageSeed(BaseModel):
    model_config = ConfigDict(extra="ignore")

    garage_id: str
    name: str
    city: str
    network: bool


class DeclarationsSeed(BaseModel):
    model_config = ConfigDict(extra="ignore")

    driver_had_valid_licence: bool = True
    alcohol_involved: bool = False
    commercial_use: bool = False
    cause: str | None = None


class EstimateLineSeed(BaseModel):
    model_config = ConfigDict(extra="ignore")

    item: str
    part_type: str
    amount_inr: int = Field(ge=0)


class ClaimSeed(BaseModel):
    model_config = ConfigDict(extra="ignore")

    claim_id: str
    policy_no: str
    claim_type: str
    incident_date: str
    reported_at: str
    garage_id: str
    description: str
    declarations: DeclarationsSeed
    documents_submitted: list[str] = Field(default_factory=list)
    estimate: list[EstimateLineSeed] = Field(default_factory=list)
    status: str
    status_updated_at: str
    reminders_sent: int = 0
    last_reminder_at: str | None = None
    approved_amount_inr: int | None = None


class SeedBundle(BaseModel):
    policies: list[PolicySeed]
    garages: list[GarageSeed]
    claims: list[ClaimSeed]


def _load_json(path: Path) -> dict[str, Any]:
    try:
        with path.open(encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError as exc:
        raise SeedError(f"Missing seed file: {path}") from exc
    except json.JSONDecodeError as exc:
        raise SeedError(f"Malformed seed file {path.name}: {exc}") from exc


def load_seed_bundle(data_dir: Path) -> SeedBundle:
    """Read and validate the three supplied JSON files as one bundle."""

    try:
        policies = [
            PolicySeed.model_validate(item)
            for item in _load_json(data_dir / "policies.json")["policies"]
        ]
        garages = [
            GarageSeed.model_validate(item)
            for item in _load_json(data_dir / "garages.json")["garages"]
        ]
        claims = [
            ClaimSeed.model_validate(item)
            for item in _load_json(data_dir / "seed_claims.json")["claims"]
        ]
    except (KeyError, TypeError, ValueError) as exc:
        raise SeedError(f"Invalid seed data: {exc}") from exc
    return SeedBundle(policies=policies, garages=garages, claims=claims)


def validate_seed_bundle(bundle: SeedBundle) -> None:
    """Reject cross-file mistakes instead of importing a half-valid queue."""

    policy_numbers = {policy.policy_no for policy in bundle.policies}
    garage_ids = {garage.garage_id for garage in bundle.garages}
    claim_ids: set[str] = set()

    if len(policy_numbers) != len(bundle.policies):
        raise SeedError("Duplicate policy numbers in policies.json")
    if len(garage_ids) != len(bundle.garages):
        raise SeedError("Duplicate garage IDs in garages.json")

    for claim in bundle.claims:
        if claim.claim_id in claim_ids:
            raise SeedError(f"Duplicate claim ID in seed data: {claim.claim_id}")
        claim_ids.add(claim.claim_id)
        if claim.policy_no not in policy_numbers:
            raise SeedError(f"Claim {claim.claim_id} references unknown policy {claim.policy_no}")
        if claim.claim_type != "theft" and claim.garage_id not in garage_ids:
            raise SeedError(f"Claim {claim.claim_id} references unknown garage {claim.garage_id}")
        if claim.status not in STATUSES:
            raise SeedError(f"Claim {claim.claim_id} has unknown status {claim.status}")
        unknown_documents = set(claim.documents_submitted) - set(DOCUMENT_TYPES)
        if unknown_documents:
            raise SeedError(
                f"Claim {claim.claim_id} declares unknown documents {sorted(unknown_documents)}"
            )


def derive_next_action(status: str) -> tuple[str | None, str | None, str | None]:
    """Return the stored next action for an imported claim's status."""

    if status == "DOCS_PENDING":
        return (
            "customer",
            "provide_documents",
            "Upload the documents the reviewer asked for.",
        )
    if status in {"MANUAL_REVIEW", "SENIOR_REVIEW", "REJECT_RECOMMENDED"}:
        return "ops", "review_claim", "Review the evidence and decide the next step."
    if status == "CUSTOMER_CONFIRMATION_PENDING":
        return "customer", "confirm_ncb", "Tell us whether you want to proceed."
    return None, None, None


def import_seed(connection: Any, data_dir: Path) -> None:
    """Insert the validated seed. Caller owns the transaction."""

    bundle = load_seed_bundle(data_dir)
    validate_seed_bundle(bundle)

    for policy in bundle.policies:
        connection.execute(
            """
            INSERT INTO policies (
                policy_id, policy_no, reg_no, reg_no_normalized, holder_first_name, city,
                make_model, first_registration_date, idv_inr, start_date, end_date,
                zero_dep_addon, ncb_percent, base_od_premium_inr
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                policy.policy_no,
                policy.policy_no,
                policy.vehicle.reg_no,
                normalize_registration(policy.vehicle.reg_no),
                policy.holder_first_name,
                policy.city,
                policy.vehicle.make_model,
                policy.vehicle.first_registration_date,
                policy.idv_inr,
                policy.start_date,
                policy.end_date,
                int(policy.zero_dep_addon),
                policy.ncb_percent,
                policy.base_od_premium_inr,
            ),
        )

    for garage in bundle.garages:
        connection.execute(
            "INSERT INTO garages (garage_id, name, city, network) VALUES (?, ?, ?, ?)",
            (garage.garage_id, garage.name, garage.city, int(garage.network)),
        )

    for claim in bundle.claims:
        owner, action_type, action_text = derive_next_action(claim.status)
        # A stolen vehicle has no repairing garage, whatever the source file says.
        garage_id = None if claim.claim_type == "theft" else claim.garage_id
        connection.execute(
            """
            INSERT INTO claims (
                claim_id, policy_id, garage_id, claim_type, incident_date, reported_at,
                description, status, status_updated_at, next_action_owner, next_action_type,
                next_action_text, driver_had_valid_licence, alcohol_involved, commercial_use,
                incident_cause, reminders_sent, last_reminder_at, approved_amount_inr,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                claim.claim_id,
                claim.policy_no,
                garage_id,
                claim.claim_type,
                claim.incident_date,
                claim.reported_at,
                claim.description,
                claim.status,
                claim.status_updated_at,
                owner,
                action_type,
                action_text,
                int(claim.declarations.driver_had_valid_licence),
                int(claim.declarations.alcohol_involved),
                int(claim.declarations.commercial_use),
                claim.declarations.cause,
                claim.reminders_sent,
                claim.last_reminder_at,
                claim.approved_amount_inr,
                claim.reported_at,
                claim.status_updated_at,
            ),
        )

        for document_type in dict.fromkeys(claim.documents_submitted):
            connection.execute(
                """
                INSERT INTO claim_documents (claim_id, document_type, source)
                VALUES (?, ?, 'declared')
                """,
                (claim.claim_id, document_type),
            )

        for line_no, line in enumerate(claim.estimate, start=1):
            connection.execute(
                """
                INSERT INTO estimate_lines (claim_id, line_no, item, part_type, amount_paise)
                VALUES (?, ?, ?, ?, ?)
                """,
                (claim.claim_id, line_no, line.item, line.part_type, line.amount_inr * 100),
            )

        connection.execute(
            """
            INSERT INTO claim_events (
                claim_id, occurred_at, actor, event_type, public_message
            ) VALUES (?, ?, 'system', 'CLAIM_FILED', ?)
            """,
            (
                claim.claim_id,
                claim.reported_at,
                f"{CLAIM_FILED_PUBLIC_MESSAGE} Reference {claim.claim_id}.",
            ),
        )
        connection.execute(
            """
            INSERT INTO claim_events (
                claim_id, occurred_at, actor, event_type, to_status, public_message
            ) VALUES (?, ?, 'system', 'STATUS_CHANGED', ?, ?)
            """,
            (
                claim.claim_id,
                claim.status_updated_at,
                claim.status,
                STATUS_PUBLIC_MESSAGES.get(
                    claim.status, f"Claim status: {status_label(claim.status)}."
                ),
            ),
        )

    connection.execute(
        "INSERT OR REPLACE INTO app_meta (key, value) VALUES ('next_claim_seq', ?)",
        (str(FIRST_SERVER_CLAIM_NUMBER),),
    )


def reset_database(connection: Any, data_dir: Path) -> None:
    """Delete every demo row and restore the seed in one transaction."""

    bundle = load_seed_bundle(data_dir)
    validate_seed_bundle(bundle)

    with transaction(connection):
        connection.execute("DELETE FROM customer_sessions")
        connection.execute("DELETE FROM notification_outbox")
        connection.execute("DELETE FROM claim_flags")
        connection.execute("DELETE FROM claim_events")
        connection.execute("DELETE FROM claim_photos")
        connection.execute("DELETE FROM estimate_lines")
        connection.execute("DELETE FROM claim_documents")
        connection.execute("DELETE FROM claims")
        connection.execute("DELETE FROM garages")
        connection.execute("DELETE FROM policies")
        connection.execute("DELETE FROM app_meta")
        import_seed(connection, data_dir)
