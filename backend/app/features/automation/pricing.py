"""Policy pricing rules from Part A: depreciation, deductible, IDV and NCB."""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from app.features.automation.models import EstimateLineFacts, PolicyFacts

DEDUCTIBLE_INR = 1_000
HIGH_VALUE_THRESHOLD_INR = 100_000
FAST_TRACK_PAYOUT_CEILING_INR = 25_000

DEPRECIATION_BY_PART: dict[str, int] = {
    "plastic": 50,
    "rubber": 50,
    "fibreglass": 30,
    "glass": 0,
    "paint": 25,
    "labour": 0,
}


def full_months_between(start: date, end: date) -> int:
    """Count complete calendar months from ``start`` to ``end``.

    A month only counts once the incident day has reached the registration day.
    """

    months = (end.year - start.year) * 12 + (end.month - start.month)
    if end.day < start.day:
        months -= 1
    return max(0, months)


def metal_depreciation_percent(car_age_months: int) -> int:
    """Return the M-4 metal depreciation rate for a car age in full months."""

    if car_age_months <= 6:
        return 0
    if car_age_months <= 12:
        return 5
    if car_age_months <= 24:
        return 10
    if car_age_months <= 36:
        return 15
    if car_age_months <= 48:
        return 25
    if car_age_months <= 60:
        return 35
    return 40


def depreciation_percent(part_type: str, car_age_months: int) -> int:
    """Return the depreciation rate for one estimate line."""

    if part_type == "metal":
        return metal_depreciation_percent(car_age_months)
    return DEPRECIATION_BY_PART.get(part_type, 0)


def gross_estimate(lines: Sequence[EstimateLineFacts]) -> int:
    """Add up the estimate as supplied by the garage, before depreciation."""

    return sum(line.amount_inr for line in lines)


def _round_rupees(value: Decimal) -> int:
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def ncb_at_stake(policy: PolicyFacts) -> int:
    """Return the renewal discount lost if this claim is paid."""

    return _round_rupees(
        Decimal(policy.ncb_percent) * Decimal(policy.base_od_premium_inr) / Decimal(100)
    )


def estimated_payout(
    policy: PolicyFacts,
    lines: Sequence[EstimateLineFacts],
    incident_date: date,
    zero_dep_applied: bool,
) -> int:
    """Apply M-3, M-4, M-5 and the M-2 IDV cap to a non-theft claim."""

    car_age_months = full_months_between(policy.first_registration_date, incident_date)
    total = Decimal(0)
    for line in lines:
        rate = 0 if zero_dep_applied else depreciation_percent(line.part_type, car_age_months)
        total += Decimal(line.amount_inr) * Decimal(100 - rate) / Decimal(100)

    payout = total - Decimal(DEDUCTIBLE_INR)
    payout = max(Decimal(0), min(Decimal(policy.idv_inr), payout))
    return _round_rupees(payout)


def theft_payout(policy: PolicyFacts) -> int:
    """M-2: a theft payout is the IDV minus the compulsory deductible."""

    return max(0, policy.idv_inr - DEDUCTIBLE_INR)
