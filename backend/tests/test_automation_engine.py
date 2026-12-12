"""B1, B2 and B3 rules: flags, triage order and notification drafts."""

from __future__ import annotations

from datetime import date

from app.domain import REQUIRED_DOCUMENTS
from app.features.automation.engine import evaluate_claim
from app.features.automation.models import (
    ClaimFacts,
    EstimateLineFacts,
    ExistingClaim,
    PolicyFacts,
)


def policy(**overrides: object) -> PolicyFacts:
    values: dict[str, object] = {
        "policy_id": "MP-TEST",
        "policy_no": "MP-TEST",
        "idv_inr": 300_000,
        "start_date": date(2026, 1, 1),
        "end_date": date(2026, 12, 31),
        "first_registration_date": date(2022, 1, 1),
        "zero_dep_addon": False,
        "ncb_percent": 20,
        "base_od_premium_inr": 10_000,
    }
    values.update(overrides)
    return PolicyFacts(**values)  # type: ignore[arg-type]


def line(part_type: str, amount_inr: int) -> EstimateLineFacts:
    return EstimateLineFacts(item="Test line", part_type=part_type, amount_inr=amount_inr)


def claim(**overrides: object) -> ClaimFacts:
    values: dict[str, object] = {
        "claim_id": "CL-TEST",
        "policy": policy(),
        "claim_type": "accident",
        "incident_date": date(2026, 8, 1),
        "reported_date": date(2026, 8, 1),
        "garage_network": True,
        "documents_submitted": frozenset(REQUIRED_DOCUMENTS["accident"]),
        "estimate": (line("metal", 10_000),),
        "driver_had_valid_licence": True,
        "alcohol_involved": False,
        "commercial_use": False,
        "cause": "collision",
    }
    values.update(overrides)
    return ClaimFacts(**values)  # type: ignore[arg-type]


def templates(result) -> list[str]:  # noqa: ANN001
    return [draft.template for draft in result.notifications]


def test_fast_track_when_payout_is_small_and_the_garage_is_network() -> None:
    result = evaluate_claim(claim(), [])

    assert result.status == "FAST_TRACK_APPROVED"
    assert result.decision_rule == "R7"
    assert result.estimated_payable_inr == 5_500
    assert result.flags == ()
    assert templates(result) == ["ACK", "APPROVED"]


def test_non_network_garage_falls_through_to_manual_review() -> None:
    result = evaluate_claim(claim(garage_network=False), [])

    assert result.status == "MANUAL_REVIEW"
    assert result.decision_rule == "R8"


def test_ncb_advisory_when_the_discount_is_worth_more_than_the_payout() -> None:
    result = evaluate_claim(claim(estimate=(line("glass", 1_500),)), [])

    assert result.status == "CUSTOMER_CONFIRMATION_PENDING"
    assert result.decision_rule == "R6"
    assert result.estimated_payable_inr == 500
    assert result.ncb_at_stake_inr == 2_000
    assert result.flags == ("NCB_ADVISORY",)
    assert templates(result) == ["ACK", "NCB_ADVISORY"]


def test_equal_payout_and_ncb_do_not_trigger_the_advisory() -> None:
    result = evaluate_claim(claim(estimate=(line("glass", 3_000),)), [])

    assert result.status == "FAST_TRACK_APPROVED"
    assert "NCB_ADVISORY" not in result.flags


def test_missing_documents_win_before_fast_track() -> None:
    result = evaluate_claim(
        claim(documents_submitted=frozenset({"RC", "DRIVING_LICENCE", "REPAIR_ESTIMATE"})),
        [],
    )

    assert result.status == "DOCS_PENDING"
    assert result.missing_documents == ("PHOTOS",)
    assert templates(result) == ["ACK", "DOCS_MISSING"]


def test_missing_documents_are_listed_in_required_order() -> None:
    result = evaluate_claim(claim(documents_submitted=frozenset()), [])

    assert result.missing_documents == ("RC", "DRIVING_LICENCE", "REPAIR_ESTIMATE", "PHOTOS")


def test_early_claim_boundary_is_strictly_before_day_fifteen() -> None:
    on_day_fourteen = evaluate_claim(
        claim(incident_date=date(2026, 1, 15), reported_date=date(2026, 1, 15)), []
    )
    on_day_fifteen = evaluate_claim(
        claim(incident_date=date(2026, 1, 16), reported_date=date(2026, 1, 16)), []
    )

    assert "EARLY_CLAIM" in on_day_fourteen.flags
    assert on_day_fourteen.status == "MANUAL_REVIEW"
    assert "EARLY_CLAIM" not in on_day_fifteen.flags


def test_late_intimation_starts_on_day_eight() -> None:
    exactly_seven = evaluate_claim(claim(reported_date=date(2026, 8, 8)), [])
    eight_days = evaluate_claim(claim(reported_date=date(2026, 8, 9)), [])

    assert "LATE_INTIMATION" not in exactly_seven.flags
    assert "LATE_INTIMATION" in eight_days.flags
    assert eight_days.status == "MANUAL_REVIEW"


def test_duplicate_ignores_rejected_claims_and_stops_after_three_days() -> None:
    close = ExistingClaim("OLD-1", date(2026, 7, 29), "SETTLED")
    far = ExistingClaim("OLD-2", date(2026, 7, 28), "SETTLED")
    rejected = ExistingClaim("OLD-3", date(2026, 7, 31), "REJECTED")

    assert "DUPLICATE_SUSPECTED" in evaluate_claim(claim(), [close]).flags
    assert "DUPLICATE_SUSPECTED" not in evaluate_claim(claim(), [far]).flags
    assert "DUPLICATE_SUSPECTED" not in evaluate_claim(claim(), [rejected]).flags


def test_total_loss_is_strictly_above_three_quarters_of_idv() -> None:
    at_limit = evaluate_claim(
        claim(policy=policy(idv_inr=40_000), estimate=(line("glass", 30_000),)), []
    )
    above_limit = evaluate_claim(
        claim(policy=policy(idv_inr=40_000), estimate=(line("glass", 30_001),)), []
    )

    assert "TOTAL_LOSS_CANDIDATE" not in at_limit.flags
    assert "TOTAL_LOSS_CANDIDATE" in above_limit.flags
    assert above_limit.status == "SENIOR_REVIEW"
    assert above_limit.decision_rule == "R4"


def test_high_value_uses_the_estimated_payout() -> None:
    result = evaluate_claim(
        claim(policy=policy(zero_dep_addon=True), estimate=(line("labour", 120_000),)), []
    )

    assert result.flags == ("HIGH_VALUE",)
    assert result.status == "SENIOR_REVIEW"


def test_zero_dep_is_limited_to_two_approved_claims_per_policy_year() -> None:
    one_approved = [ExistingClaim("OLD-1", date(2026, 3, 1), "APPROVED")]
    two_approved = one_approved + [ExistingClaim("OLD-2", date(2026, 4, 1), "SETTLED")]

    first = evaluate_claim(claim(policy=policy(zero_dep_addon=True)), one_approved)
    third = evaluate_claim(claim(policy=policy(zero_dep_addon=True)), two_approved)

    assert first.zero_dep_applied is True
    assert "ZERO_DEP_EXHAUSTED" not in first.flags
    assert third.zero_dep_applied is False
    assert "ZERO_DEP_EXHAUSTED" in third.flags
    assert third.estimated_payable_inr == 5_500


def test_policy_inactive_wins_before_exclusions() -> None:
    result = evaluate_claim(
        claim(
            incident_date=date(2027, 1, 1),
            reported_date=date(2027, 1, 2),
            alcohol_involved=True,
        ),
        [],
    )

    assert result.status == "REJECT_RECOMMENDED"
    assert result.decision_rule == "R1"
    assert result.estimated_payable_inr == 0
    assert result.flags == ("POLICY_INACTIVE",)
    assert templates(result) == ["ACK"]


def test_exclusion_zeroes_the_payout_and_sends_no_rejection_message() -> None:
    result = evaluate_claim(claim(cause="mechanical_breakdown"), [])

    assert result.status == "REJECT_RECOMMENDED"
    assert result.decision_rule == "R2"
    assert result.estimated_payable_inr == 0
    assert result.flags == ("EXCLUSION",)
    assert templates(result) == ["ACK"]


def test_theft_always_reaches_senior_review() -> None:
    result = evaluate_claim(
        claim(
            claim_type="theft",
            documents_submitted=frozenset(REQUIRED_DOCUMENTS["theft"]),
            estimate=(),
        ),
        [],
    )

    assert result.status == "SENIOR_REVIEW"
    assert result.decision_rule == "R4"
    assert result.estimated_payable_inr == 299_000
    assert "HIGH_VALUE" in result.flags
