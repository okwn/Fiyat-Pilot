from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal
from statistics import median as _py_median
from typing import Optional

from fiyatpilot_shared.models.analysis import AnalysisCreateRequest
from fiyatpilot_shared.models.normalized_listing import NormalizedListing
from fiyatpilot_shared.models.relevance import ListingRelevance, MatchTier
from fiyatpilot_pricing_engine.condition import compute_condition_multiplier
from fiyatpilot_pricing_engine.outliers import filter_prices_iqr_trim
from fiyatpilot_pricing_engine.recency import parse_posted_age_days


# -----------------------------
# Editable pricing constants
# -----------------------------

# Outlier filtering
DEFAULT_IQR_MULTIPLIER = 1.5
DEFAULT_TRIM_PERCENT = 0.10  # remove bottom/top 10% after IQR
MIN_PRICES_AFTER_FILTER = 3
MIN_ALLOWED_PRICE = Decimal("1000")

# Weighted pricing model
RECENCY_TAU_DAYS = 14.0  # higher -> less penalty for older listings
SOURCE_RELIABILITY: dict[str, float] = {
    "sahibinden": 0.95,
    "letgo": 0.80,
    "dolap": 0.85,
}
MATCH_TIER_BASE: dict[MatchTier, float] = {
    MatchTier.exact_match: 1.00,
    MatchTier.near_match: 0.85,
    MatchTier.weak_match: 0.55,
    MatchTier.rejected: 0.00,
}

# Condition adjustment (based on user-provided condition signals)
COSMETIC_BASE = 5.0
BATTERY_BASE = 50.0

WEIGHT_COSMETIC_TERM = 0.08
WEIGHT_BATTERY_TERM = 0.06
BONUS_WARRANTY = 0.05
BONUS_INVOICE = 0.03
BONUS_BOX = 0.02
PENALTY_ISSUE_NOTES = 0.06

MIN_CONDITION_MULTIPLIER = Decimal("0.85")
MAX_CONDITION_MULTIPLIER = Decimal("1.15")

# Quick vs premium multipliers around market_price
QUICK_SALE_MULTIPLIER = Decimal("0.88")
PREMIUM_MULTIPLIER = Decimal("1.12")

# Fee model (for suggested_net_price)
DEFAULT_MARKETPLACE_FEE_RATE = Decimal("0.12")  # 12%


@dataclass(frozen=True)
class PriceRecommendation:
    quick_sale_price: Decimal
    market_price: Decimal
    premium_price: Decimal
    suggested_net_price: Decimal
    confidence_score: float
    explanation: str


def _parse_posted_age_days(posted_at_text: Optional[str]) -> float:
    return parse_posted_age_days(posted_at_text)


def _weighted_average(items: list[Decimal], weights: list[float]) -> Decimal:
    total_w = 0.0
    acc = Decimal("0")
    for value, w in zip(items, weights):
        if w <= 0:
            continue
        acc += value * Decimal(str(w))
        total_w += w
    if total_w <= 0:
        return Decimal("0")
    return acc / Decimal(str(total_w))


def _percentile(sorted_values: list[Decimal], percentile: float) -> Decimal:
    """
    Simple deterministic percentile for small lists.
    percentile in [0,100]
    """
    if not sorted_values:
        raise ValueError("Cannot compute percentile of empty list")
    if percentile <= 0:
        return sorted_values[0]
    if percentile >= 100:
        return sorted_values[-1]

    k = (len(sorted_values) - 1) * (percentile / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_values[int(k)]
    d0 = sorted_values[int(f)]
    d1 = sorted_values[int(c)]
    return d0 + (d1 - d0) * Decimal(str(k - f))


def _filter_prices(
    prices: list[Decimal],
    *,
    iqr_multiplier: float = DEFAULT_IQR_MULTIPLIER,
    trim_percent: float = DEFAULT_TRIM_PERCENT,
) -> tuple[list[Decimal], dict[str, object]]:
    return filter_prices_iqr_trim(
        prices,
        min_allowed_price=MIN_ALLOWED_PRICE,
        iqr_multiplier=iqr_multiplier,
        trim_percent=trim_percent,
    )


def _compute_condition_multiplier(analysis_request: AnalysisCreateRequest) -> Decimal:
    return compute_condition_multiplier(
        analysis_request=analysis_request,
        cosmetic_base=COSMETIC_BASE,
        battery_base=BATTERY_BASE,
        weight_cosmetic_term=WEIGHT_COSMETIC_TERM,
        weight_battery_term=WEIGHT_BATTERY_TERM,
        bonus_warranty=BONUS_WARRANTY,
        bonus_invoice=BONUS_INVOICE,
        bonus_box=BONUS_BOX,
        penalty_issue_notes=PENALTY_ISSUE_NOTES,
        min_multiplier=MIN_CONDITION_MULTIPLIER,
        max_multiplier=MAX_CONDITION_MULTIPLIER,
    )


def compute_price_recommendation(
    *,
    analysis_request: AnalysisCreateRequest,
    matched_listings: list[tuple[NormalizedListing, ListingRelevance]],
    excluded_listings: list[tuple[NormalizedListing, ListingRelevance]] | None = None,
) -> PriceRecommendation:
    """
    Deterministic pricing recommendation engine.

    Inputs:
    - matched_listings: typically already filtered by match tier (exact/near)
    - excluded_listings: optional extra context for explanation
    """
    if not matched_listings:
        raise ValueError("Cannot compute pricing: no matched listings")

    included_prices: list[Decimal] = []
    filtered_pairs: list[tuple[NormalizedListing, ListingRelevance]] = []

    for nl, rel in matched_listings:
        if nl.price_try is None:
            continue
        if rel.match_tier in (MatchTier.exact_match, MatchTier.near_match) and nl.price_try >= MIN_ALLOWED_PRICE:
            included_prices.append(nl.price_try)
            filtered_pairs.append((nl, rel))

    if not included_prices:
        raise ValueError("No numeric prices available in matched listings")

    try:
        filtered_prices, filter_meta = _filter_prices(included_prices)
    except Exception as e:
        filtered_prices = included_prices
        filter_meta = {"error": str(e), "used_unfiltered": True}

    if len(filtered_prices) < MIN_PRICES_AFTER_FILTER:
        weighted_avg = Decimal(str(_py_median(included_prices)))
        market_confidence = 0.35
        filter_meta["fallback"] = "median_unfiltered_due_to_low_count"
    else:
        price_set = set(filtered_prices)
        weighted_prices: list[Decimal] = []
        weights: list[float] = []
        per_listing_debug: list[dict[str, object]] = []

        for nl, rel in filtered_pairs:
            if nl.price_try is None or nl.price_try not in price_set:
                continue

            age_days = _parse_posted_age_days(nl.posted_at_text)
            recency_weight = (
                math.exp(-age_days / RECENCY_TAU_DAYS) if age_days < 900 else 0.05
            )
            reliability = SOURCE_RELIABILITY.get(nl.source, 0.7)
            tier_base = MATCH_TIER_BASE.get(rel.match_tier, 0.0)
            match_quality = 0.7 * rel.relevance_score + 0.3 * tier_base
            match_quality = max(0.0, min(1.0, match_quality))

            w = recency_weight * reliability * match_quality
            if w <= 0:
                continue

            weighted_prices.append(nl.price_try)
            weights.append(w)
            per_listing_debug.append(
                {
                    "source": nl.source,
                    "title": nl.title,
                    "price_try": str(nl.price_try),
                    "age_days": age_days,
                    "recency_weight": recency_weight,
                    "reliability": reliability,
                    "match_quality": match_quality,
                    "weight": w,
                    "match_tier": rel.match_tier.value,
                    "relevance_score": rel.relevance_score,
                }
            )

        if not weighted_prices:
            weighted_avg = Decimal(str(_py_median(included_prices)))
        else:
            weighted_avg = _weighted_average(weighted_prices, weights)

        market_confidence = 0.55
        filter_meta["debug_weights_sample"] = per_listing_debug[:5]

    condition_multiplier = _compute_condition_multiplier(analysis_request)
    market_price = weighted_avg * condition_multiplier
    quick_sale_price = market_price * QUICK_SALE_MULTIPLIER
    premium_price = market_price * PREMIUM_MULTIPLIER

    fee_rate = DEFAULT_MARKETPLACE_FEE_RATE
    suggested_net_price = premium_price * (Decimal("1") - fee_rate)

    spread = Decimal("0")
    if len(filtered_prices) >= 2:
        spread = (max(filtered_prices) - min(filtered_prices)) / (market_price or Decimal("1"))

    spread_penalty = float(
        min(1.0, max(0.0, (float(spread) - 0.05) / 0.45))
    ) * 0.25

    match_density = min(1.0, len(matched_listings) / 6.0)
    base_conf = 0.35 + 0.40 * match_density + market_confidence - spread_penalty
    confidence_score = max(0.0, min(1.0, base_conf))

    included_summary = f"Matched listings provided: {len(matched_listings)}"
    condition_summary = (
        f"condition_multiplier={condition_multiplier:.4f} "
        f"(cosmetic={analysis_request.cosmetic_score}/10, battery={analysis_request.battery_health}%, "
        f"warranty={analysis_request.warranty}, invoice={analysis_request.invoice}, box={analysis_request.box}, "
        f"issue_notes_present={bool(analysis_request.issue_notes)})"
    )
    net_fee_summary = f"fee_rate={fee_rate} -> suggested_net_price = premium_price * (1-fee_rate)"

    explanation_lines = [
        "Pricing rationale (deterministic):",
        included_summary,
        f"Outlier filtering: median + IQR (multiplier={DEFAULT_IQR_MULTIPLIER}) + trimmed (percent={DEFAULT_TRIM_PERCENT}).",
        f"Filter meta: {filter_meta}.",
        "Weighted pricing: recency decays with age_days, source reliability multiplies, match_quality combines relevance_score and tier base.",
        f"Market base (before condition): {weighted_avg}.",
        condition_summary,
        f"Multipliers: quick_sale={QUICK_SALE_MULTIPLIER}, premium={PREMIUM_MULTIPLIER}.",
        net_fee_summary,
        f"Confidence score={confidence_score:.2f}.",
    ]

    return PriceRecommendation(
        quick_sale_price=quick_sale_price.quantize(Decimal("1")),
        market_price=market_price.quantize(Decimal("1")),
        premium_price=premium_price.quantize(Decimal("1")),
        suggested_net_price=suggested_net_price.quantize(Decimal("1")),
        confidence_score=confidence_score,
        explanation="\n".join(explanation_lines),
    )

