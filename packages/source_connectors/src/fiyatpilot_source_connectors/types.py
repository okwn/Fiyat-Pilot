from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field

from fiyatpilot_shared.models.normalized_listing import SellerType


class RawListing(BaseModel):
    source: str
    source_url: str
    title: str

    raw_price_text: Optional[str] = None
    city: Optional[str] = None
    seller_type: Optional[SellerType] = None
    posted_at_text: Optional[str] = None
    description: Optional[str] = None
    image_count: Optional[int] = None

    brand: Optional[str] = None
    model: Optional[str] = None
    cpu: Optional[str] = None
    gpu: Optional[str] = None
    ram_gb: Optional[int] = None
    storage_gb: Optional[int] = None
    storage_type: Optional[str] = None

    cosmetic_score_guess: Optional[float] = Field(default=None, ge=0, le=10)
    warranty_guess: Optional[bool] = None
    invoice_guess: Optional[bool] = None

    raw_source_payload: Optional[dict[str, Any]] = None

