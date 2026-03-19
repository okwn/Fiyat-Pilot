from __future__ import annotations

from decimal import Decimal
from enum import Enum
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_serializer


class MatchTier(str, Enum):
    exact_match = "exact_match"
    near_match = "near_match"
    weak_match = "weak_match"
    rejected = "rejected"


class FieldRelevance(BaseModel):
    field: str
    weight: float
    score: float = Field(ge=0.0, le=1.0)
    query_value: Optional[str] = None
    listing_value: Optional[str] = None
    matched: bool


class ListingRelevanceExplanation(BaseModel):
    why_matched: list[str]
    what_mismatched: list[str]
    per_field: list[FieldRelevance]

    # For debugging/auditing when schema evolves.
    evidence: dict[str, Any] = Field(default_factory=dict)


class ListingRelevance(BaseModel):
    normalized_listing_id: UUID
    source: str
    source_url: str
    title: str

    # Canonical price parsed from the listing (if present).
    price_try: Optional[Decimal] = None

    relevance_score: float = Field(ge=0.0, le=1.0)
    match_tier: MatchTier
    explanation: ListingRelevanceExplanation

    @field_serializer("price_try", when_used="json")
    def _serialize_price_try(self, value: Decimal | None) -> str | None:
        if value is None:
            return None
        return str(value)


class AnalysisRelevance(BaseModel):
    included: list[ListingRelevance]
    excluded: list[ListingRelevance]

