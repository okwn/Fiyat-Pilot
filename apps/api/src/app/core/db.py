from __future__ import annotations

import asyncpg
from asyncpg import Pool

from app.core.settings import get_settings


async def create_db_pool() -> Pool:
    settings = get_settings()
    # Small pool for local dev/scaffold; increase for production.
    return await asyncpg.create_pool(
        dsn=settings.database_url,
        min_size=1,
        max_size=5,
    )


async def ensure_schema(pool: Pool) -> None:
    # Scaffold schema: analyses store the request payload + computed result.
    await pool.execute(
        """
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
        CREATE INDEX IF NOT EXISTS idx_normalized_listing_relevance_analysis_id
          ON normalized_listing_relevance(analysis_id);
        CREATE INDEX IF NOT EXISTS idx_normalized_listing_relevance_tier
          ON normalized_listing_relevance(match_tier);

        CREATE TABLE IF NOT EXISTS analysis_job_errors (
          id uuid PRIMARY KEY,
          created_at timestamptz NOT NULL DEFAULT now(),
          analysis_id uuid NOT NULL,
          job_attempt int NOT NULL,
          stage text NULL,
          error_message text NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_analysis_job_errors_analysis_id
          ON analysis_job_errors(analysis_id);

        CREATE TABLE IF NOT EXISTS analysis_dead_letters (
          id uuid PRIMARY KEY,
          created_at timestamptz NOT NULL DEFAULT now(),
          analysis_id uuid NOT NULL,
          job_attempt int NOT NULL,
          payload_json jsonb NOT NULL,
          error_message text NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_analysis_dead_letters_created_at
          ON analysis_dead_letters(created_at);
        """
    )


async def close_db_pool(pool: Pool) -> None:
    await pool.close()

