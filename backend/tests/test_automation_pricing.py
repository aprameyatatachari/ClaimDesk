"""Part A pricing: age, depreciation, deductible, IDV cap and NCB."""

from __future__ import annotations

from datetime import date

from app.features.automation.models import EstimateLineFacts, PolicyFacts
from app.features.automation.pricing import (
    depreciation_percent,
    estimated_payout,
    full_months_between,
    metal_depreciation_percent,
    ncb_at_stake,
    theft_payout,
)


def policy(**overrides: object) -> PolicyFacts:
    values: dict[str, object] = {
        "policy_id": "MP-TEST",
        "policy_no": "MP-TEST",
        "idv_inr": 380_000,
        "start_date": date(2026, 7, 1),
        "end_date": date(2027, 6, 30),
        "first_registration_date": date(2019, 7, 1),
        "zero_dep_addon": False,
        "ncb_percent": 50,
        "base_od_premium_inr": 8_000,
    }
    values.update(overrides)
    return PolicyFacts(**values)  # type: ignore[arg-type]


def line(part_type: str, amount_inr: int) -> EstimateLineFacts:
    return EstimateLineFacts(item="Test line", part_type=part_type, amount_inr=amount_inr)


def test_full_months_only_count_after_the_registration_day() -> None:
    assert full_months_between(date(2026, 1, 15), date(2026, 2, 14)) == 0
    assert full_months_between(date(2026, 1, 15), date(2026, 2, 15)) == 1
    assert full_months_between(date(2025, 1, 15), date(2026, 1, 14)) == 11
    assert full_months_between(date(2026, 2, 1), date(2026, 1, 1)) == 0


def test_metal_depreciation_boundaries() -> None:
    expected = {
        6: 0,
        7: 5,
        12: 5,
        13: 10,
        24: 10,
        25: 15,
        36: 15,
        37: 25,
        48: 25,
        49: 35,
        60: 35,
        61: 40,
    }
    assert {age: metal_depreciation_percent(age) for age in expected} == expected


def test_fixed_part_depreciation_rates() -> None:
    assert depreciation_percent("plastic", 0) == 50
    assert depreciation_percent("rubber", 0) == 50
    assert depreciation_percent("fibreglass", 0) == 30
    assert depreciation_percent("glass", 0) == 0
    assert depreciation_percent("paint", 0) == 25
    assert depreciation_percent("labour", 0) == 0


def test_non_theft_payout_applies_depreciation_and_deductible() -> None:
    payout = estimated_payout(
        policy(),
        [line("plastic", 7_000), line("paint", 3_000), line("labour", 2_000)],
        date(2026, 12, 1),
        zero_dep_applied=False,
    )

    assert payout == 6_750


def test_zero_dep_addon_removes_depreciation() -> None:
    payout = estimated_payout(
        policy(),
        [line("plastic", 7_000), line("paint", 3_000), line("labour", 2_000)],
        date(2026, 12, 1),
        zero_dep_applied=True,
    )

    assert payout == 11_000


def test_payout_is_capped_at_idv_and_floored_at_zero() -> None:
    assert (
        estimated_payout(
            policy(idv_inr=100_000), [line("metal", 1_000_000)], date(2026, 12, 1), False
        )
        == 100_000
    )
    assert estimated_payout(policy(), [line("glass", 500)], date(2026, 12, 1), False) == 0


def test_payout_rounds_the_final_rupee() -> None:
    payout = estimated_payout(policy(), [line("glass", 1_001)], date(2026, 12, 1), False)

    assert payout == 1


def test_ncb_uses_the_percentage_not_the_raw_number() -> None:
    assert ncb_at_stake(policy()) == 4_000
    assert ncb_at_stake(policy(ncb_percent=33, base_od_premium_inr=1_001)) == 330


def test_theft_payout_is_idv_minus_deductible() -> None:
    assert theft_payout(policy(idv_inr=400_000)) == 399_000
    assert theft_payout(policy(idv_inr=500)) == 0
