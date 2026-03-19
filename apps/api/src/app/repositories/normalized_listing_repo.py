from __future__ import annotations

from typing import Optional
from uuid import UUID

from asyncpg import Pool

from fiyatpilot_shared.models.normalized_listing import NormalizedListing, SellerType


def _to_seller_type(value: str | None) -> SellerType | None:
    if value is None:
        return None
    try:
        return SellerType(value)
    except Exception:
        return None


async def list_normalized_listings(
    pool: Pool,
    *,
    analysis_id: UUID | None,
    source: str | None,
    limit: int,
    offset: int,
) -> list[dict]:
    rows = await pool.fetch(
        """
        SELECT
          id,
          created_at,
          analysis_id,
          source,
          source_url,
          title,
          raw_price_text,
          price_try,
          city,
          seller_type,
          posted_at_text,
          description,
          image_count,
          brand,
          model,
          cpu,
          gpu,
          ram_gb,
          storage_gb,
          storage_type,
          cosmetic_score_guess,
          warranty_guess,
          invoice_guess
        FROM normalized_listings
        WHERE
          ($1::uuid IS NULL OR analysis_id = $1)
          AND ($2::text IS NULL OR source = $2)
        ORDER BY created_at DESC
        LIMIT $3 OFFSET $4
        """,
        analysis_id,
        source,
        limit,
        offset,
    )

    results: list[dict] = []
    for row in rows:
        # Note: we intentionally keep the response as a dict to avoid
        # strict validation on every db row while the schema evolves.
        results.append(
            {
                "id": row["id"],
                "created_at": row["created_at"].isoformat(),
                "analysis_id": row["analysis_id"],
                **NormalizedListing(
                    source=row["source"],
                    source_url=row["source_url"],
                    title=row["title"],
                    raw_price_text=row["raw_price_text"],
                    price_try=row["price_try"],
                    city=row["city"],
                    seller_type=_to_seller_type(row["seller_type"]),
                    posted_at_text=row["posted_at_text"],
                    description=row["description"],
                    image_count=row["image_count"],
                    brand=row["brand"],
                    model=row["model"],
                    cpu=row["cpu"],
                    gpu=row["gpu"],
                    ram_gb=row["ram_gb"],
                    storage_gb=row["storage_gb"],
                    storage_type=row["storage_type"],
                    cosmetic_score_guess=row["cosmetic_score_guess"],
                    warranty_guess=row["warranty_guess"],
                    invoice_guess=row["invoice_guess"],
                    raw_source_payload=None,
                ).model_dump(mode="json"),
            }
        )
    return results


async def get_normalized_listing(
    pool: Pool,
    *,
    listing_id: UUID,
) -> Optional[dict]:
    row = await pool.fetchrow(
        """
        SELECT
          id,
          created_at,
          analysis_id,
          source,
          source_url,
          title,
          raw_price_text,
          price_try,
          city,
          seller_type,
          posted_at_text,
          description,
          image_count,
          brand,
          model,
          cpu,
          gpu,
          ram_gb,
          storage_gb,
          storage_type,
          cosmetic_score_guess,
          warranty_guess,
          invoice_guess,
          raw_source_payload
        FROM normalized_listings
        WHERE id = $1
        """,
        listing_id,
    )
    if row is None:
        return None

    return {
        "id": row["id"],
        "created_at": row["created_at"].isoformat(),
        "analysis_id": row["analysis_id"],
        **NormalizedListing(
            source=row["source"],
            source_url=row["source_url"],
            title=row["title"],
            raw_price_text=row["raw_price_text"],
            price_try=row["price_try"],
            city=row["city"],
            seller_type=_to_seller_type(row["seller_type"]),
            posted_at_text=row["posted_at_text"],
            description=row["description"],
            image_count=row["image_count"],
            brand=row["brand"],
            model=row["model"],
            cpu=row["cpu"],
            gpu=row["gpu"],
            ram_gb=row["ram_gb"],
            storage_gb=row["storage_gb"],
            storage_type=row["storage_type"],
            cosmetic_score_guess=row["cosmetic_score_guess"],
            warranty_guess=row["warranty_guess"],
            invoice_guess=row["invoice_guess"],
            raw_source_payload=row["raw_source_payload"],
        ).model_dump(mode="json"),
    }

