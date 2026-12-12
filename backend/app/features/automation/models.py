"""Typed facts and results for the Level 2 automation engine."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class PolicyFacts:
    """The policy fields the automation rules depend on."""

    policy_id: str
    policy_no: str
    idv_inr: int
    start_date: date
    end_date: date
    first_registration_date: date
    zero_dep_addon: bool
    ncb_percent: int
    base_od_premium_inr: int


@dataclass(frozen=True)
class EstimateLineFacts:
    """One repair-estimate line in whole rupees."""

    item: str
    part_type: str
    amount_inr: int


@dataclass(frozen=True)
class ExistingClaim:
    """The minimum claim facts needed for duplicate and zero-dep checks."""

    claim_id: str
    incident_date: date
    status: str


@dataclass(frozen=True)
class ClaimFacts:
    """Everything the rules need to decide a newly filed claim."""

    claim_id: str | None
    policy: PolicyFacts
    claim_type: str
    incident_date: date
    reported_date: date
    garage_network: bool
    documents_submitted: frozenset[str]
    estimate: tuple[EstimateLineFacts, ...]
    driver_had_valid_licence: bool
    alcohol_involved: bool
    commercial_use: bool
    cause: str | None


@dataclass(frozen=True)
class NotificationDraft:
    """One message queued for the outbox."""

    template: str
    recipient: str
    payload: dict[str, object]


@dataclass(frozen=True)
class ClaimEvaluation:
    """The complete automated decision for one claim."""

    status: str
    flags: tuple[str, ...]
    flag_reasons: dict[str, str]
    estimated_payable_inr: int
    ncb_at_stake_inr: int
    missing_documents: tuple[str, ...]
    notifications: tuple[NotificationDraft, ...]
    decision_rule: str
    decision_reason: str
    gross_estimate_inr: int
    zero_dep_applied: bool
