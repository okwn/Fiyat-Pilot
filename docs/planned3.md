# Connector Boundaries + Source Risk Management (Planned)

This document explains how the ingestion architecture is meant to stay modular, safe, and replaceable while we add real marketplace integrations.

## Connector boundaries

Connectors live under `packages/source_connectors` and have a strict contract:
- A connector only knows how to:
  - fetch (or load) listing data from *one* marketplace source
  - translate its native payload into `RawListing`
- A connector must not:
  - normalize into the canonical schema
  - score relevance
  - compute prices

Normalization happens in `packages/normalization`:
- It converts `RawListing` -> `NormalizedListing`
- It parses/standardizes:
  - `raw_price_text` -> `price_try`
  - structured specs if present
  - confidence-related guesses (if derivable)

Orchestration happens in the worker pipeline:
- It decides which connectors are enabled
- It tolerates partial failures (one source down must not fail the whole analysis)
- It persists normalized listings to Postgres

## Legal and compliance caution

When we add live scraping:
- Each source’s robots.txt and terms must be reviewed before any automated access.
- We will prefer:
  - official APIs
  - partner feeds
  - user-provided uploads (where possible)
- We will implement rate limiting and caching to reduce load.
- We will design for “graceful degradation”:
  - if a connector is blocked, the worker still completes using other sources.

## Caching strategy (planned)

For production:
- Connector responses should be cached per:
  - source
  - normalized query hash
  - time window (TTL)
- Cache keys should include schema/version markers to avoid stale parsing.

## Source risk management

Sources can be unpredictable:
- HTML structure changes
- missing fields
- anti-bot measures
- inconsistent currency/price formatting

Mitigations:
- connector-level try/catch so the worker continues with other sources
- per-source parsing validation (track parse failures, not just total failures)
- storing `raw_source_payload` in `normalized_listings` for debugging and auditability

## Phase plan

Current scaffold:
- fixture-based connectors (no live scraping)
- deterministic normalization + DB persistence

Next phase:
- add a connector registry with per-source versioning
- add fixture tests and sample payload regression checks
- replace parsing with robust live integration per source (one by one)

