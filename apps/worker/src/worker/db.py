from __future__ import annotations

import json
from typing import Any, Optional
from uuid import UUID, uuid4

import asyncpg
from asyncpg import Pool

from fiyatpilot_shared.models.analysis import AnalysisResult, AnalysisStatus
from fiyatpilot_shared.models.relevance import ListingRelevance
from fiyatpilot_shared.models.normalized_listing import NormalizedListing, SellerType

ANALYSES_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS analyses (
  id uuid PRIMARY KEY,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  status text NOT NULL CHECK (
    status IN (
      'queued',
      'collecting_listings',
      'normalizing',
      'scoring',
      'completed',
      'failed'
    )
  ),
  request_json jsonb NOT NULL,
  result_json jsonb NULL,
  error_message text NULL
);

CREATE INDEX IF NOT EXISTS idx_analyses_status ON analyses(status);

CREATE TABLE IF NOT EXISTS normalized_listings (
  id uuid PRIMARY KEY,
  created_at timestamptz NOT NULL DEFAULT now(),
  analysis_id uuid NULL,

  source text NOT NULL,
  source_url text NOT NULL,
  title text NOT NULL,

  raw_price_text text NULL,
  price_try numeric NULL,

  city text NULL,
  seller_type text NULL,
  posted_at_text text NULL,
  description text NULL,
  image_count int NULL,

  brand text NULL,
  model text NULL,
  cpu text NULL,
  gpu text NULL,
  ram_gb int NULL,
  storage_gb int NULL,
  storage_type text NULL,

  cosmetic_score_guess double precision NULL,
  warranty_guess boolean NULL,
  invoice_guess boolean NULL,

  raw_source_payload jsonb NULL,

  UNIQUE(analysis_id, source, source_url)
);

CREATE INDEX IF NOT EXISTS idx_normalized_listings_analysis_id ON normalized_listings(analysis_id);

CREATE TABLE IF NOT EXISTS normalized_listing_relevance (
  analysis_id uuid NOT NULL,
  normalized_listing_id uuid NOT NULL,
  relevance_score numeric NOT NULL,
  match_tier text NOT NULL,
  explanation_json jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (analysis_id, normalized_listing_id)
);

CREATE INDEX IF NOT EXISTS idx_normalized_listing_relevance_analysis_id ON normalized_listing_relevance(analysis_id);

CREATE TABLE IF NOT EXISTS analysis_job_errors (
  id uuid PRIMARY KEY,
  created_at timestamptz NOT NULL DEFAULT now(),
  analysis_id uuid NOT NULL,
  job_attempt int NOT NULL,
  stage text NULL,
  error_message text NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_analysis_job_errors_analysis_id ON analysis_job_errors(analysis_id);

CREATE TABLE IF NOT EXISTS analysis_dead_letters (
  id uuid PRIMARY KEY,
  created_at timestamptz NOT NULL DEFAULT now(),
  analysis_id uuid NOT NULL,
  job_attempt int NOT NULL,
  payload_json jsonb NOT NULL,
  error_message text NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_analysis_dead_letters_created_at ON analysis_dead_letters(created_at);
"""


async def create_db_pool(*, database_url: str) -> Pool:
    return await asyncpg.create_pool(
        dsn=database_url,
        min_size=1,
        max_size=5,
    )


async def ensure_schema(pool: Pool) -> None:
    await pool.execute(ANALYSES_SCHEMA_SQL)


async def get_analysis_request_json(pool: Pool, *, analysis_id: UUID) -> dict[str, Any]:
    row = await pool.fetchrow(
        "SELECT request_json FROM analyses WHERE id = $1",
        analysis_id,
    )
    if row is None:
        raise KeyError(f"analysis_id not found: {analysis_id}")
    return row["request_json"]


async def update_analysis_status(
    pool: Pool,
    *,
    analysis_id: UUID,
    status: AnalysisStatus,
    result: Optional[AnalysisResult] = None,
    error_message: Optional[str] = None,
) -> None:
    result_json = None
    if result is not None:
        result_json = result.model_dump(mode="json")

    await pool.execute(
        """
        UPDATE analyses
        SET
          status = $2,
          updated_at = now(),
          result_json = $3::jsonb,
          error_message = $4
        WHERE id = $1
        """,
        analysis_id,
        status.value,
        json.dumps(result_json) if result_json is not None else None,
        error_message,
    )


async def insert_normalized_listings(
    pool: Pool,
    *,
    analysis_id: UUID,
    listings: list[NormalizedListing],
) -> None:
    if not listings:
        return

    # Insert one-by-one for scaffold simplicity.
    # Later: use executemany for throughput.
    for listing in listings:
        row = listing.model_dump(mode="python")

        seller_type: str | None = None
        if isinstance(row.get("seller_type"), SellerType):
            seller_type = row["seller_type"].value

        listing_id = uuid4()
        await pool.execute(
            """
            INSERT INTO normalized_listings (
              id,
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
            )
            VALUES (
              $1, $2, $3, $4, $5,
              $6, $7, $8, $9, $10,
              $11, $12, $13, $14,
              $15, $16, $17, $18,
              $19, $20, $21, $22,
              $23
            )
            ON CONFLICT (analysis_id, source, source_url) DO NOTHING
            """,
            listing_id,
            analysis_id,
            row["source"],
            row["source_url"],
            row["title"],
            row.get("raw_price_text"),
            row.get("price_try"),
            row.get("city"),
            seller_type,
            row.get("posted_at_text"),
            row.get("description"),
            row.get("image_count"),
            row.get("brand"),
            row.get("model"),
            row.get("cpu"),
            row.get("gpu"),
            row.get("ram_gb"),
            row.get("storage_gb"),
            row.get("storage_type"),
            row.get("cosmetic_score_guess"),
            row.get("warranty_guess"),
            row.get("invoice_guess"),
            row.get("raw_source_payload"),
        )


async def list_normalized_listings_by_analysis_id(
    pool: Pool,
    *,
    analysis_id: UUID,
) -> list[tuple[UUID, NormalizedListing]]:
    rows = await pool.fetch(
        """
        SELECT
          id,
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
        WHERE analysis_id = $1
        ORDER BY created_at ASC
        """,
        analysis_id,
    )

    results: list[tuple[UUID, NormalizedListing]] = []
    for row in rows:
        st = (
            SellerType(row["seller_type"]) if row["seller_type"] is not None else None
        )
        listing = NormalizedListing(
            source=row["source"],
            source_url=row["source_url"],
            title=row["title"],
            raw_price_text=row["raw_price_text"],
            price_try=row["price_try"],
            city=row["city"],
            seller_type=st,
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
        )
        results.append((row["id"], listing))
    return results


async def insert_listing_relevance(
    pool: Pool,
    *,
    analysis_id: UUID,
    relevances: list[ListingRelevance],
) -> None:
    if not relevances:
        return

    for rel in relevances:
        await pool.execute(
            """
            INSERT INTO normalized_listing_relevance (
              analysis_id,
              normalized_listing_id,
              relevance_score,
              match_tier,
              explanation_json
            )
            VALUES ($1, $2, $3, $4, $5::jsonb)
            ON CONFLICT (analysis_id, normalized_listing_id) DO UPDATE
            SET
              relevance_score = EXCLUDED.relevance_score,
              match_tier = EXCLUDED.match_tier,
              explanation_json = EXCLUDED.explanation_json,
              created_at = now()
            """,
            analysis_id,
            rel.normalized_listing_id,
            rel.relevance_score,
            rel.match_tier.value,
            rel.explanation.model_dump(mode="json"),
        )


async def insert_analysis_job_error(
    pool: Pool,
    *,
    analysis_id: UUID,
    job_attempt: int,
    stage: str | None,
    error_message: str,
) -> None:
    await pool.execute(
        """
        INSERT INTO analysis_job_errors (id, analysis_id, job_attempt, stage, error_message)
        VALUES ($1, $2, $3, $4, $5)
        """,
        uuid4(),
        analysis_id,
        job_attempt,
        stage,
        error_message,
    )


async def insert_analysis_dead_letter(
    pool: Pool,
    *,
    analysis_id: UUID,
    job_attempt: int,
    payload: dict[str, Any],
    error_message: str,
) -> None:
    await pool.execute(
        """
        INSERT INTO analysis_dead_letters (id, analysis_id, job_attempt, payload_json, error_message)
        VALUES ($1, $2, $3, $4::jsonb, $5)
        """,
        uuid4(),
        analysis_id,
        job_attempt,
        json.dumps(payload),
        error_message,
    )

