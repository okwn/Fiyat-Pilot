from __future__ import annotations

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel
from typing import Any

from app.repositories.normalized_listing_repo import (
    get_normalized_listing,
    list_normalized_listings,
)
from app.core.auth import require_admin

admin_router = APIRouter(dependencies=[Depends(require_admin)])


class NormalizedListingAdminResponse(BaseModel):
    # Core identifying fields + normalized schema fields.
    id: UUID
    created_at: str
    analysis_id: Optional[UUID] = None

    source: str
    source_url: str
    title: str

    raw_price_text: Optional[str] = None
    price_try: Optional[str] = None

    city: Optional[str] = None
    seller_type: Optional[str] = None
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

    cosmetic_score_guess: Optional[float] = None
    warranty_guess: Optional[bool] = None
    invoice_guess: Optional[bool] = None

    raw_source_payload: Optional[dict[str, Any]] = None


@admin_router.get(
    "/normalized-listings",
    response_model=list[NormalizedListingAdminResponse],
)
async def admin_list_normalized_listings(
    request: Request,
    analysis_id: Optional[UUID] = Query(default=None),
    source: Optional[str] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[dict]:
    pool = request.app.state.db_pool
    return await list_normalized_listings(
        pool,
        analysis_id=analysis_id,
        source=source,
        limit=limit,
        offset=offset,
    )


@admin_router.get(
    "/normalized-listings/{listing_id}",
    response_model=NormalizedListingAdminResponse,
)
async def admin_get_normalized_listing(
    listing_id: UUID,
    request: Request,
) -> dict:
    pool = request.app.state.db_pool
    row = await get_normalized_listing(pool, listing_id=listing_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Normalized listing not found")
    return row

