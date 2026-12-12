"""The Level 2 claim automation engine: B1 documents, B2 flags and B3 triage."""

from __future__ import annotations

from datetime import timedelta

from app.domain import DOCUMENT_LABELS, REQUIRED_DOCUMENTS
from app.features.automation.models import ClaimEvaluation, ClaimFacts, ExistingClaim
from app.features.automation.notifications import new_claim_notifications
from app.features.automation.pricing import (
    FAST_TRACK_PAYOUT_CEILING_INR,
    HIGH_VALUE_THRESHOLD_INR,
    estimated_payout,
    gross_estimate,
    ncb_at_stake,
    theft_payout,
)

APPROVED_STATUSES: frozenset[str] = frozenset({"FAST_TRACK_APPROVED", "APPROVED", "SETTLED"})
DUPLICATE_IGNORED_STATUSES: frozenset[str] = frozenset({"REJECTED", "AUTO_CLOSED"})

EARLY_CLAIM_WINDOW_DAYS = 15
LATE_INTIMATION_DAYS = 7
DUPLICATE_WINDOW_DAYS = 3
TOTAL_LOSS_IDV_PERCENT = 75
EXCLUSION_CAUSE_MARKERS: tuple[str, ...] = ("mechanical", "electrical", "wear")


def missing_documents(claim_type: str, submitted: frozenset[str]) -> tuple[str, ...]:
    """Return exactly the B1 documents the claim has not supplied."""

    required = REQUIRED_DOCUMENTS.get(claim_type, ())
    return tuple(document for document in required if document not in submitted)


def _approved_claims_in_policy_year(
    facts: ClaimFacts, existing_claims: list[ExistingClaim]
) -> list[ExistingClaim]:
    policy = facts.policy
    return [
        claim
        for claim in existing_claims
        if claim.claim_id != facts.claim_id
        and claim.status in APPROVED_STATUSES
        and policy.start_date <= claim.incident_date <= policy.end_date
    ]


def _is_policy_active(facts: ClaimFacts) -> bool:
    policy = facts.policy
    return policy.start_date <= facts.incident_date <= policy.end_date


def _exclusion_reasons(facts: ClaimFacts) -> list[str]:
    reasons: list[str] = []
    if not facts.driver_had_valid_licence:
        reasons.append("the driver did not have a valid licence")
    if facts.alcohol_involved:
        reasons.append("alcohol or drugs were involved")
    if facts.commercial_use:
        reasons.append("the private car was used commercially")
    cause = (facts.cause or "").lower()
    if any(marker in cause for marker in EXCLUSION_CAUSE_MARKERS):
        reasons.append("the cause was mechanical or electrical breakdown, or wear and tear")
    return reasons


def _has_duplicate(facts: ClaimFacts, existing_claims: list[ExistingClaim]) -> bool:
    for other in existing_claims:
        if other.claim_id == facts.claim_id:
            continue
        if other.status in DUPLICATE_IGNORED_STATUSES:
            continue
        if abs((other.incident_date - facts.incident_date).days) <= DUPLICATE_WINDOW_DAYS:
            return True
    return False


def _add_flag(flags: list[str], reasons: dict[str, str], flag: str, reason: str) -> None:
    if flag not in reasons:
        flags.append(flag)
        reasons[flag] = reason


def evaluate_claim(facts: ClaimFacts, existing_claims: list[ExistingClaim]) -> ClaimEvaluation:
    """Apply B1, B2 and B3 to one claim. The first matching rule wins."""

    policy = facts.policy
    missing = missing_documents(facts.claim_type, facts.documents_submitted)
    approved_claims = _approved_claims_in_policy_year(facts, existing_claims)
    zero_dep_applied = policy.zero_dep_addon and len(approved_claims) < 2
    gross = gross_estimate(facts.estimate)

    if facts.claim_type == "theft":
        payout = theft_payout(policy)
    else:
        payout = estimated_payout(policy, facts.estimate, facts.incident_date, zero_dep_applied)

    ncb = ncb_at_stake(policy)
    flags: list[str] = []
    reasons: dict[str, str] = {}

    if facts.incident_date < policy.start_date + timedelta(days=EARLY_CLAIM_WINDOW_DAYS):
        _add_flag(
            flags,
            reasons,
            "EARLY_CLAIM",
            "The incident was less than 15 days after the policy started.",
        )

    days_to_report = (facts.reported_date - facts.incident_date).days
    if days_to_report > LATE_INTIMATION_DAYS:
        _add_flag(
            flags,
            reasons,
            "LATE_INTIMATION",
            f"The claim was reported {days_to_report} days after the incident; the limit is 7.",
        )

    if _has_duplicate(facts, existing_claims):
        _add_flag(
            flags,
            reasons,
            "DUPLICATE_SUSPECTED",
            "Another active claim on this policy has an incident date within 3 days.",
        )

    if facts.claim_type != "theft" and gross * 100 > policy.idv_inr * TOTAL_LOSS_IDV_PERCENT:
        _add_flag(
            flags,
            reasons,
            "TOTAL_LOSS_CANDIDATE",
            f"The gross estimate of ₹{gross:,} is more than 75% of the IDV.",
        )

    inactive = not _is_policy_active(facts)
    exclusion_reasons = _exclusion_reasons(facts)
    # R1 and R2 zero the payout, so HIGH_VALUE must be judged on the final figure.
    rejected = inactive or bool(exclusion_reasons)
    if rejected:
        payout = 0
    elif payout > HIGH_VALUE_THRESHOLD_INR:
        _add_flag(
            flags,
            reasons,
            "HIGH_VALUE",
            f"The estimated payout of ₹{payout:,} is above ₹1,00,000.",
        )

    if policy.zero_dep_addon and len(approved_claims) >= 2:
        _add_flag(
            flags,
            reasons,
            "ZERO_DEP_EXHAUSTED",
            "The zero-depreciation add-on is limited to 2 approved claims per policy year.",
        )

    if inactive:
        status = "REJECT_RECOMMENDED"
        rule = "R1"
        reason = (
            f"The incident date {facts.incident_date.isoformat()} is outside the policy period "
            f"{policy.start_date.isoformat()} to {policy.end_date.isoformat()}."
        )
        _add_flag(flags, reasons, "POLICY_INACTIVE", "The incident was outside the policy period.")
    elif exclusion_reasons:
        status = "REJECT_RECOMMENDED"
        rule = "R2"
        reason = "A policy exclusion applies: " + "; ".join(exclusion_reasons) + "."
        _add_flag(
            flags,
            reasons,
            "EXCLUSION",
            "The declarations show a policy exclusion: " + "; ".join(exclusion_reasons) + ".",
        )
    elif missing:
        status = "DOCS_PENDING"
        rule = "R3"
        reason = (
            "Missing required documents: "
            + ", ".join(DOCUMENT_LABELS.get(code, code.lower()) for code in missing)
            + "."
        )
    elif (
        facts.claim_type == "theft" or "TOTAL_LOSS_CANDIDATE" in reasons or "HIGH_VALUE" in reasons
    ):
        status = "SENIOR_REVIEW"
        rule = "R4"
        if facts.claim_type == "theft":
            reason = "A theft claim needs a senior reviewer."
        elif "TOTAL_LOSS_CANDIDATE" in reasons:
            reason = "The gross estimate is above 75% of the IDV, so this may be a total loss."
        else:
            reason = "The estimated payout is above ₹1,00,000."
    elif any(flag in reasons for flag in ("EARLY_CLAIM", "LATE_INTIMATION", "DUPLICATE_SUSPECTED")):
        status = "MANUAL_REVIEW"
        rule = "R5"
        reason = "A reviewer must check: " + "; ".join(
            reasons[flag]
            for flag in ("EARLY_CLAIM", "LATE_INTIMATION", "DUPLICATE_SUSPECTED")
            if flag in reasons
        )
    elif ncb > 0 and payout < ncb:
        status = "CUSTOMER_CONFIRMATION_PENDING"
        rule = "R6"
        reason = (
            f"The NCB at stake (₹{ncb:,}) is higher than the estimated payout "
            f"(₹{payout:,}). The customer decides whether to proceed."
        )
        _add_flag(flags, reasons, "NCB_ADVISORY", reason)
    elif payout <= FAST_TRACK_PAYOUT_CEILING_INR and facts.garage_network:
        status = "FAST_TRACK_APPROVED"
        rule = "R7"
        reason = (
            f"The payout is ₹{payout:,}, within the ₹{FAST_TRACK_PAYOUT_CEILING_INR:,} "
            "fast-track limit, and the garage is in the network."
        )
    else:
        status = "MANUAL_REVIEW"
        rule = "R8"
        reason = "No fast-track rule matched; a reviewer must assess the claim."

    notifications = new_claim_notifications(status, payout, ncb, missing)

    return ClaimEvaluation(
        status=status,
        flags=tuple(flags),
        flag_reasons=reasons,
        estimated_payable_inr=payout,
        ncb_at_stake_inr=ncb,
        missing_documents=missing,
        notifications=notifications,
        decision_rule=rule,
        decision_reason=reason,
        gross_estimate_inr=gross,
        zero_dep_applied=zero_dep_applied,
    )
