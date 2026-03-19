import sys
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest


# Ensure local imports work without installing the package.
PRICING_ENGINE_DIR = Path(__file__).resolve().parents[1]
PACKAGES_DIR = Path(__file__).resolve().parents[2]
sys.path.append(str(PRICING_ENGINE_DIR / "src"))
sys.path.append(str(PACKAGES_DIR / "shared" / "src"))


from fiyatpilot_pricing_engine.pricing import compute_price_recommendation  # noqa: E402
from fiyatpilot_shared.models.analysis import AnalysisCreateRequest, AnalysisStorageType  # noqa: E402
from fiyatpilot_shared.models.normalized_listing import NormalizedListing  # noqa: E402
from fiyatpilot_shared.models.relevance import ListingRelevance, ListingRelevanceExplanation, MatchTier  # noqa: E402


def _make_listing(*, source: str, title: str, price: Decimal, posted_at_text: str, match_tier: MatchTier, relevance_score: float) -> tuple[NormalizedListing, ListingRelevance]:
    nl = NormalizedListing(
        source=source,
        source_url=f"https://example.com/{title}",
        title=title,
        raw_price_text=f"{price} TL",
        price_try=price,
        posted_at_text=posted_at_text,
        city="Istanbul",
        seller_type=None,
        brand="Apple",
        model="M1",
        cpu=None,
        gpu=None,
        ram_gb=None,
        storage_gb=None,
        storage_type=None,
        cosmetic_score_guess=None,
        warranty_guess=None,
        invoice_guess=None,
        raw_source_payload=None,
    )

    explanation = ListingRelevanceExplanation(
        why_matched=["brand/model fuzzy match"],
        what_mismatched=[],
        per_field=[],
        evidence={},
    )

    return (
        nl,
        ListingRelevance(
            normalized_listing_id=uuid4(),
            source=source,
            source_url=nl.source_url,
            title=title,
            relevance_score=relevance_score,
            match_tier=match_tier,
            explanation=explanation,
        ),
    )


def test_outlier_filtering_median_iqr_trim() -> None:
    # Condition neutral request so we can reason about base pricing.
    req = AnalysisCreateRequest(
        category="Laptop",
        brand="Apple",
        model="MacBook Pro 14 M1",
        cpu="Apple M1",
        gpu="8-core GPU",
        ram_gb=16,
        storage_gb=512,
        storage_type=AnalysisStorageType.ssd,
        cosmetic_score=5.0,
        battery_health=50.0,
        warranty=False,
        invoice=False,
        box=False,
        city="Istanbul",
        issue_notes=None,
        free_text_description=None,
    )

    # One extreme outlier should be removed by IQR filtering.
    listings = [
        _make_listing(
            source="sahibinden",
            title="comp-1",
            price=Decimal("10000"),
            posted_at_text="3 gün önce",
            match_tier=MatchTier.exact_match,
            relevance_score=1.0,
        ),
        _make_listing(
            source="sahibinden",
            title="comp-2",
            price=Decimal("10200"),
            posted_at_text="3 gün önce",
            match_tier=MatchTier.exact_match,
            relevance_score=1.0,
        ),
        _make_listing(
            source="sahibinden",
            title="comp-3",
            price=Decimal("9800"),
            posted_at_text="3 gün önce",
            match_tier=MatchTier.exact_match,
            relevance_score=1.0,
        ),
        _make_listing(
            source="sahibinden",
            title="outlier",
            price=Decimal("150000"),
            posted_at_text="3 gün önce",
            match_tier=MatchTier.exact_match,
            relevance_score=1.0,
        ),
    ]

    rec = compute_price_recommendation(
        analysis_request=req,
        matched_listings=listings,
    )

    # Should be close to the non-outlier cluster (around 10k), not influenced by 150k.
    assert rec.market_price >= Decimal("9500")
    assert rec.market_price <= Decimal("10500")


def test_condition_multiplier_changes_market_price() -> None:
    base_req = AnalysisCreateRequest(
        category="Laptop",
        brand="Apple",
        model="MacBook Pro 14 M1",
        cpu="Apple M1",
        gpu="8-core GPU",
        ram_gb=16,
        storage_gb=512,
        storage_type=AnalysisStorageType.ssd,
        cosmetic_score=2.0,
        battery_health=30.0,
        warranty=False,
        invoice=False,
        box=False,
        city="Istanbul",
        issue_notes=None,
        free_text_description=None,
    )

    base_dump = base_req.model_dump()
    base_dump.update(
        {
            "cosmetic_score": 9.0,
            "battery_health": 90.0,
            "warranty": True,
            "invoice": True,
            "box": True,
            "issue_notes": None,
        }
    )
    good_req = AnalysisCreateRequest(**base_dump)

    listings = [
        _make_listing(
            source="sahibinden",
            title="comp",
            price=Decimal("10000"),
            posted_at_text="1 hafta önce",
            match_tier=MatchTier.near_match,
            relevance_score=0.9,
        ),
        _make_listing(
            source="dolap",
            title="comp-2",
            price=Decimal("10100"),
            posted_at_text="1 hafta önce",
            match_tier=MatchTier.near_match,
            relevance_score=0.9,
        ),
        _make_listing(
            source="letgo",
            title="comp-3",
            price=Decimal("9900"),
            posted_at_text="1 hafta önce",
            match_tier=MatchTier.near_match,
            relevance_score=0.9,
        ),
    ]

    rec_base = compute_price_recommendation(
        analysis_request=base_req,
        matched_listings=listings,
    )
    rec_good = compute_price_recommendation(
        analysis_request=good_req,
        matched_listings=listings,
    )

    assert rec_good.market_price > rec_base.market_price


def test_no_prices_raises() -> None:
    req = AnalysisCreateRequest(
        category="Laptop",
        brand="Apple",
        model="MacBook Pro 14 M1",
        cpu="Apple M1",
        gpu="8-core GPU",
        ram_gb=16,
        storage_gb=512,
        storage_type=AnalysisStorageType.ssd,
        cosmetic_score=5.0,
        battery_health=50.0,
        warranty=False,
        invoice=False,
        box=False,
        city="Istanbul",
        issue_notes=None,
        free_text_description=None,
    )

    nl = NormalizedListing(
        source="sahibinden",
        source_url="https://example.com/x",
        title="no-price",
        raw_price_text=None,
        price_try=None,
        posted_at_text="3 gün önce",
        city="Istanbul",
        seller_type=None,
        brand=None,
        model=None,
        cpu=None,
        gpu=None,
        ram_gb=None,
        storage_gb=None,
        storage_type=None,
        cosmetic_score_guess=None,
        warranty_guess=None,
        invoice_guess=None,
        raw_source_payload=None,
    )

    explanation = ListingRelevanceExplanation(
        why_matched=["missing"],
        what_mismatched=["price_try missing"],
        per_field=[],
        evidence={},
    )

    rel = ListingRelevance(
        normalized_listing_id=uuid4(),
        source="sahibinden",
        source_url=nl.source_url,
        title=nl.title,
        relevance_score=1.0,
        match_tier=MatchTier.exact_match,
        explanation=explanation,
    )

    with pytest.raises(ValueError):
        compute_price_recommendation(
            analysis_request=req,
            matched_listings=[(nl, rel)],
        )

