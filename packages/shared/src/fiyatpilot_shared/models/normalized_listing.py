from __future__ import annotations

from decimal import Decimal
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field, field_serializer


class SellerType(str, Enum):
    individual = "individual"
    corporate = "corporate"
    unknown = "unknown"


class NormalizedListing(BaseModel):
    source: str
    source_url: str
    title: str

    raw_price_text: Optional[str] = None
    price_try: Optional[Decimal] = None

    city: Optional[str] = None
    seller_type: Optional[SellerType] = None
    posted_at_text: Optional[str] = None
    description: Optional[str] = None
    image_count: Optional[int] = None

    # Structured specs (if available).
    brand: Optional[str] = None
    model: Optional[str] = None
    cpu: Optional[str] = None
    gpu: Optional[str] = None
    ram_gb: Optional[int] = None
    storage_gb: Optional[int] = None
    storage_type: Optional[str] = None

    # Guesses derived from listing details/keywords (not the user-provided condition).
    cosmetic_score_guess: Optional[float] = Field(
        default=None, ge=0, le=10, description="0-10 guess derived from listing details."
    )
    warranty_guess: Optional[bool] = None
    invoice_guess: Optional[bool] = None

    # Keep original payload for debugging + schema evolution.
    raw_source_payload: Optional[dict[str, Any]] = None

    @field_serializer("price_try", when_used="json")
    def _serialize_price_try(self, value: Decimal | None) -> str | None:
        if value is None:
            return None
        return str(value)

