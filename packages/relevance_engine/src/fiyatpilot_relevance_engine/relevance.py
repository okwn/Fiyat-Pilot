from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Any, Optional

from fiyatpilot_shared.models.analysis import AnalysisCreateRequest
from fiyatpilot_shared.models.normalized_listing import NormalizedListing
from fiyatpilot_shared.models.relevance import (
    FieldRelevance,
    ListingRelevance,
    ListingRelevanceExplanation,
    MatchTier,
)


def _norm_text(value: str | None) -> str:
    if not value:
        return ""
    v = value.lower().strip()
    v = re.sub(r"[^a-z0-9]+", " ", v)
    v = re.sub(r"\s+", " ", v).strip()
    return v


def _token_set(value: str | None) -> set[str]:
    v = _norm_text(value)
    return set(v.split(" ")) if v else set()


def _fuzzy_ratio(a: str | None, b: str | None) -> float:
    a_n = _norm_text(a)
    b_n = _norm_text(b)
    if not a_n or not b_n:
        return 0.0
    return SequenceMatcher(None, a_n, b_n).ratio()


def _contains_or_fuzzy(a: str | None, b: str | None) -> float:
    a_n = _norm_text(a)
    b_n = _norm_text(b)
    if not a_n or not b_n:
        return 0.0
    if a_n in b_n or b_n in a_n:
        return 1.0
    ratio = _fuzzy_ratio(a_n, b_n)
    if ratio >= 0.9:
        return 0.9
    if ratio >= 0.75:
        return 0.6
    if ratio >= 0.6:
        return 0.4
    if ratio >= 0.4:
        return 0.2
    return 0.0


def _numeric_similarity(query_value: int | None, listing_value: int | None) -> float:
    if query_value is None or listing_value is None:
        return 0.0
    q = float(query_value)
    l = float(listing_value)
    if q <= 0 or l <= 0:
        return 0.0
    # Relative distance (0 is perfect match).
    rel = abs(q - l) / max(q, l)
    # Map to score: rel=0 ->1, rel=0.1 -> ~0.9, rel=0.25 -> ~0.7, rel>=0.6 -> 0.
    score = 1.0 - min(rel, 0.6) / 0.6
    # So rel>0.6 becomes 0, rel=0.3 becomes 0.5.
    return max(0.0, min(1.0, score))


def _storage_type_score(query: str | None, listing: str | None) -> float:
    q = _norm_text(query)
    l = _norm_text(listing)
    if not q or not l:
        return 0.0

    # Normalize common variants.
    q_map = {"ssd": "ssd", "solid state": "ssd", "hdd": "hdd", "hard disk": "hdd"}
    l_map = {"ssd": "ssd", "solid state": "ssd", "hdd": "hdd", "hard disk": "hdd"}
    q_norm = q_map.get(q, q)
    l_norm = l_map.get(l, l)

    if q_norm == l_norm:
        return 1.0
    # Allow "other" to match anything weakly.
    if q_norm == "other" or l_norm == "other":
        return 0.35
    return 0.0


def _tier_from_score(
    *,
    score: float,
    cpu_score: float,
    gpu_score: float,
    storage_type_score: float,
    storage_score: float,
) -> MatchTier:
    # Hard reject if both core components don't match.
    if cpu_score <= 0.05 and gpu_score <= 0.05:
        return MatchTier.rejected

    if score >= 0.9:
        return MatchTier.exact_match
    if score >= 0.75:
        return MatchTier.near_match
    if score >= 0.45:
        return MatchTier.weak_match
    if storage_type_score <= 0.05 and storage_score <= 0.25:
        return MatchTier.rejected
    return MatchTier.rejected


def compute_listing_relevance(
    *,
    analysis_request: AnalysisCreateRequest,
    normalized_listing: NormalizedListing,
    normalized_listing_id: Any,
) -> ListingRelevance:
    """
    Deterministic relevance scoring + explainable output.

    Weights reflect which fields are most important for comparability.
    """
    weights = {
        "brand": 0.18,
        "model": 0.18,
        "cpu": 0.16,
        "gpu": 0.16,
        "ram_gb": 0.10,
        "storage_gb": 0.12,
        "storage_type": 0.10,
    }

    evidence: dict[str, Any] = {"title": normalized_listing.title}

    brand_q = analysis_request.brand
    brand_l = normalized_listing.brand

    # Title-based fuzzy match for messy listings.
    brand_title_ratio = _fuzzy_ratio(brand_q, normalized_listing.title)
    brand_component_score = max(
        _contains_or_fuzzy(brand_q, brand_l),
        0.65 * brand_title_ratio,
    )

    model_q = analysis_request.model
    model_l = normalized_listing.model
    model_title_ratio = _fuzzy_ratio(model_q, normalized_listing.title)
    model_component_score = max(
        _contains_or_fuzzy(model_q, model_l),
        0.65 * model_title_ratio,
    )

    cpu_component_score = _contains_or_fuzzy(
        analysis_request.cpu, normalized_listing.cpu
    )
    gpu_component_score = _contains_or_fuzzy(
        analysis_request.gpu, normalized_listing.gpu
    )

    ram_component_score = _numeric_similarity(
        analysis_request.ram_gb, normalized_listing.ram_gb
    )
    storage_component_score = _numeric_similarity(
        analysis_request.storage_gb, normalized_listing.storage_gb
    )
    storage_type_component_score = _storage_type_score(
        getattr(analysis_request.storage_type, "value", analysis_request.storage_type),
        normalized_listing.storage_type,
    )

    per_field: list[FieldRelevance] = []
    total = 0.0

    def add_field(field: str, q: Optional[str], l: Optional[str], score: float) -> None:
        nonlocal total
        w = weights[field]
        matched = score >= 0.8
        per_field.append(
            FieldRelevance(
                field=field,
                weight=w,
                score=score,
                query_value=q,
                listing_value=l,
                matched=matched,
            )
        )
        total += w * score

    add_field("brand", brand_q, brand_l, brand_component_score)
    add_field("model", model_q, model_l, model_component_score)
    add_field("cpu", analysis_request.cpu, normalized_listing.cpu, cpu_component_score)
    add_field("gpu", analysis_request.gpu, normalized_listing.gpu, gpu_component_score)
    add_field("ram_gb", str(analysis_request.ram_gb), str(normalized_listing.ram_gb) if normalized_listing.ram_gb is not None else None, ram_component_score)
    add_field("storage_gb", str(analysis_request.storage_gb), str(normalized_listing.storage_gb) if normalized_listing.storage_gb is not None else None, storage_component_score)
    add_field(
        "storage_type",
        str(getattr(analysis_request.storage_type, "value", analysis_request.storage_type)),
        normalized_listing.storage_type,
        storage_type_component_score,
    )

    # Clamp total because weights sum to 1.0 in this scaffold.
    score = max(0.0, min(1.0, total))
    tier = _tier_from_score(
        score=score,
        cpu_score=cpu_component_score,
        gpu_score=gpu_component_score,
        storage_type_score=storage_type_component_score,
        storage_score=storage_component_score,
    )

    why_matched: list[str] = []
    what_mismatched: list[str] = []

    if brand_component_score >= 0.8:
        why_matched.append(f"Brand matches ({brand_q}).")
    elif brand_component_score <= 0.2:
        what_mismatched.append(f"Brand mismatch: expected {brand_q}, got {brand_l or 'unknown'}.")

    if model_component_score >= 0.8:
        why_matched.append("Model matches (including fuzzy title evidence).")
    elif model_component_score <= 0.2:
        what_mismatched.append(
            f"Model mismatch: expected {model_q}, got {model_l or 'unknown'}.")

    if cpu_component_score >= 0.8:
        why_matched.append("CPU matches.")
    elif cpu_component_score <= 0.2:
        what_mismatched.append(
            f"CPU mismatch: expected {analysis_request.cpu}, got {normalized_listing.cpu or 'unknown'}."
        )

    if gpu_component_score >= 0.8:
        why_matched.append("GPU matches.")
    elif gpu_component_score <= 0.2:
        what_mismatched.append(
            f"GPU mismatch: expected {analysis_request.gpu}, got {normalized_listing.gpu or 'unknown'}."
        )

    if ram_component_score >= 0.7:
        why_matched.append(f"RAM is close ({analysis_request.ram_gb}GB).")
    elif ram_component_score <= 0.25:
        what_mismatched.append(
            f"RAM differs: expected {analysis_request.ram_gb}GB, got {normalized_listing.ram_gb or 'unknown'}GB."
        )

    if storage_component_score >= 0.7:
        why_matched.append(
            f"Storage is close ({analysis_request.storage_gb}GB)."
        )
    elif storage_component_score <= 0.25:
        what_mismatched.append(
            f"Storage differs: expected {analysis_request.storage_gb}GB, got {normalized_listing.storage_gb or 'unknown'}GB."
        )

    if storage_type_component_score >= 0.8:
        why_matched.append("Storage type matches.")
    elif storage_type_component_score <= 0.2:
        what_mismatched.append(
            f"Storage type mismatch: expected {getattr(analysis_request.storage_type, 'value', analysis_request.storage_type)}, got {normalized_listing.storage_type or 'unknown'}."
        )

    # Keep output compact but meaningful.
    if not why_matched:
        why_matched.append("Low/partial matches were found across multiple fields.")
    if not what_mismatched:
        what_mismatched.append("No major mismatches detected for comparable specs.")

    explanation = ListingRelevanceExplanation(
        why_matched=why_matched,
        what_mismatched=what_mismatched,
        per_field=per_field,
        evidence=evidence,
    )

    return ListingRelevance(
        normalized_listing_id=normalized_listing_id,
        source=normalized_listing.source,
        source_url=normalized_listing.source_url,
        title=normalized_listing.title,
        relevance_score=score,
        match_tier=tier,
        explanation=explanation,
    )


