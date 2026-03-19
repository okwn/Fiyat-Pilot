from __future__ import annotations

from decimal import Decimal
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_serializer
from fiyatpilot_shared.models.relevance import AnalysisRelevance


class AnalysisStorageType(str, Enum):
    ssd = "ssd"
    hdd = "hdd"
    other = "other"


class AnalysisStatus(str, Enum):
    queued = "queued"
    collecting_listings = "collecting_listings"
    normalizing = "normalizing"
    scoring = "scoring"
    completed = "completed"
    failed = "failed"


class AnalysisCreateRequest(BaseModel):
    category: str = Field(min_length=2, max_length=60)
    brand: str = Field(min_length=2, max_length=80)
    model: str = Field(min_length=1, max_length=80)

    cpu: str = Field(min_length=2, max_length=120)
    gpu: str = Field(min_length=2, max_length=120)

    ram_gb: int = Field(ge=1, le=512)
    storage_gb: int = Field(ge=1, le=8192)
    storage_type: AnalysisStorageType

    # 0-10 scale provided by the seller.
    cosmetic_score: float = Field(ge=0, le=10)
    # Percent health (0-100).
    battery_health: float = Field(ge=0, le=100)

    warranty: bool = Field(default=False)
    invoice: bool = Field(default=False)
    box: bool = Field(default=False)

    city: str = Field(min_length=2, max_length=80)

    issue_notes: Optional[str] = Field(
        default=None,
        max_length=2000,
        description="Known defects, missing parts, or issues.",
    )
    free_text_description: Optional[str] = Field(
        default=None,
        max_length=4000,
        description="Additional seller notes and context.",
    )


class AnalysisCreateResponse(BaseModel):
    id: UUID
    status: AnalysisStatus


class AnalysisResult(BaseModel):
    quick_sale_price: Decimal
    market_price: Decimal
    premium_price: Decimal
    suggested_net_price: Decimal
    confidence_score: float = Field(ge=0, le=1)
    explanation: str

    @field_serializer(
        "quick_sale_price",
        "market_price",
        "premium_price",
        "suggested_net_price",
        when_used="json",
    )
    def _serialize_decimal(self, value: Decimal) -> str:
        return str(value)


class AnalysisGetResponse(BaseModel):
    id: UUID
    status: AnalysisStatus
    error_message: Optional[str] = None

    created_at: Optional[str] = None
    request: Optional[AnalysisCreateRequest] = None

    result: Optional[AnalysisResult] = None
    relevance: Optional[AnalysisRelevance] = None


class AnalysisListItem(BaseModel):
    id: UUID
    created_at: str
    status: AnalysisStatus
    error_message: Optional[str] = None
    result: Optional[AnalysisResult] = None
    included_count: Optional[int] = None
    excluded_count: Optional[int] = None

