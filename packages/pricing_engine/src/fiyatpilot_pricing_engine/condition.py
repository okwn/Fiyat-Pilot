from __future__ import annotations

from decimal import Decimal

from fiyatpilot_shared.models.analysis import AnalysisCreateRequest


def compute_condition_multiplier(
    *,
    analysis_request: AnalysisCreateRequest,
    cosmetic_base: float,
    battery_base: float,
    weight_cosmetic_term: float,
    weight_battery_term: float,
    bonus_warranty: float,
    bonus_invoice: float,
    bonus_box: float,
    penalty_issue_notes: float,
    min_multiplier: Decimal,
    max_multiplier: Decimal,
) -> Decimal:
    """
    Explicit condition adjustment formula based on user-provided inputs.
    """
    cosmetic_term = (
        Decimal(str(analysis_request.cosmetic_score)) - Decimal(str(cosmetic_base))
    ) / Decimal("10")
    battery_term = (
        Decimal(str(analysis_request.battery_health)) - Decimal(str(battery_base))
    ) / Decimal("50")

    base = Decimal("1")
    base += Decimal(str(weight_cosmetic_term)) * cosmetic_term
    base += Decimal(str(weight_battery_term)) * battery_term

    if analysis_request.warranty:
        base += Decimal(str(bonus_warranty))
    if analysis_request.invoice:
        base += Decimal(str(bonus_invoice))
    if analysis_request.box:
        base += Decimal(str(bonus_box))
    if analysis_request.issue_notes:
        base -= Decimal(str(penalty_issue_notes))

    return max(min_multiplier, min(max_multiplier, base))

