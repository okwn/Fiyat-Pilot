from __future__ import annotations

import asyncio
from typing import Any
from uuid import UUID

import time

from fiyatpilot_shared.models.analysis import AnalysisCreateRequest, AnalysisResult, AnalysisStatus
from fiyatpilot_shared.models.normalized_listing import NormalizedListing
from fiyatpilot_shared.models.relevance import MatchTier
from fiyatpilot_source_connectors.connectors import fetch_raw_listings
from fiyatpilot_source_connectors.registry import get_enabled_connectors
from fiyatpilot_normalization.normalization import normalize_raw_listings

from fiyatpilot_relevance_engine.relevance import compute_listing_relevance
from fiyatpilot_pricing_engine.pricing import compute_price_recommendation
from worker.db import (
    insert_listing_relevance,
    insert_normalized_listings,
    list_normalized_listings_by_analysis_id,
    update_analysis_status,
)

class AnalysisPipelineError(RuntimeError):
    def __init__(self, *, stage: str, message: str) -> None:
        super().__init__(message)
        self.stage = stage


def _clamp(value: float, *, min_value: float, max_value: float) -> float:
    return max(min_value, min(max_value, value))


async def run_analysis_pipeline(
    *,
    pool,
    analysis_id: UUID,
    request_json: dict[str, Any],
    worker_settings: Any,
    redis_client: Any,
) -> None:
    request = AnalysisCreateRequest.model_validate(request_json)

    stage = "collecting_listings"
    try:
        await update_analysis_status(
            pool,
            analysis_id=analysis_id,
            status=AnalysisStatus.collecting_listings,
        )
        await asyncio.sleep(0.2)

        connectors = get_enabled_connectors(settings=worker_settings)
        now = int(time.time())

        # Source-level circuit breaker: skip connectors when disabled_until is in the future.
        active_connectors = []
        for connector in connectors:
            source = getattr(connector, "source", "unknown")
            disabled_until_key = f"fiyatpilot:cb:{source}:disabled_until"
            disabled_until_raw = await redis_client.get(disabled_until_key)
            disabled_until = int(disabled_until_raw) if disabled_until_raw else 0
            if disabled_until > now:
                continue
            active_connectors.append(connector)

        fetch_result = await fetch_raw_listings(
            connectors=active_connectors,
            query=request,
        )

        # Reset/advance circuit breaker failure counters.
        threshold = int(worker_settings.circuit_breaker_failure_threshold)
        cooldown = int(worker_settings.circuit_breaker_cooldown_seconds)

        # For connectors that ran successfully, reset failure counter.
        for connector in active_connectors:
            source = getattr(connector, "source", "unknown")
            failures_key = f"fiyatpilot:cb:{source}:failures"
            if fetch_result.failures_by_source.get(source, 0) == 0:
                await redis_client.set(failures_key, "0")

        # For connectors that failed, increment and disable if threshold reached.
        for source, failure_count in fetch_result.failures_by_source.items():
            if failure_count <= 0:
                continue
            failures_key = f"fiyatpilot:cb:{source}:failures"
            failures = await redis_client.incrby(failures_key, failure_count)
            if failures >= threshold:
                disabled_until_key = f"fiyatpilot:cb:{source}:disabled_until"
                await redis_client.set(
                    disabled_until_key, str(now + cooldown)
                )

        raw_listings = fetch_result.listings

        stage = "normalizing"
        await update_analysis_status(
            pool,
            analysis_id=analysis_id,
            status=AnalysisStatus.normalizing,
        )
        await asyncio.sleep(0.1)

        normalized = normalize_raw_listings(raw_listings)
        await insert_normalized_listings(
            pool,
            analysis_id=analysis_id,
            listings=normalized,
        )

        stage = "scoring"
        await update_analysis_status(
            pool,
            analysis_id=analysis_id,
            status=AnalysisStatus.scoring,
        )
        await asyncio.sleep(0.2)

        normalized_rows = await list_normalized_listings_by_analysis_id(
            pool,
            analysis_id=analysis_id,
        )

        normalized_listings_for_scoring = [
            (nl_id, nl) for (nl_id, nl) in normalized_rows
        ]

        relevances = [
            compute_listing_relevance(
                analysis_request=request,
                normalized_listing=nl,
                normalized_listing_id=nl_id,
            )
            for (nl_id, nl) in normalized_listings_for_scoring
        ]

        await insert_listing_relevance(
            pool,
            analysis_id=analysis_id,
            relevances=relevances,
        )

        included_pairs: list[tuple[NormalizedListing, Any]] = []
        excluded_pairs: list[tuple[NormalizedListing, Any]] = []
        for (nl_id, nl), rel in zip(normalized_listings_for_scoring, relevances):
            if rel.match_tier in (MatchTier.exact_match, MatchTier.near_match):
                included_pairs.append((nl, rel))
            else:
                excluded_pairs.append((nl, rel))

        pricing = compute_price_recommendation(
            analysis_request=request,
            matched_listings=included_pairs,
            excluded_listings=excluded_pairs,
        )

        result = AnalysisResult(
            quick_sale_price=pricing.quick_sale_price,
            market_price=pricing.market_price,
            premium_price=pricing.premium_price,
            suggested_net_price=pricing.suggested_net_price,
            confidence_score=pricing.confidence_score,
            explanation=pricing.explanation,
        )

        await update_analysis_status(
            pool,
            analysis_id=analysis_id,
            status=AnalysisStatus.completed,
            result=result,
        )
    except Exception as e:
        raise AnalysisPipelineError(stage=stage, message=str(e)) from e

