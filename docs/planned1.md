# System Vision (Planned)

FiyatPilot turns messy second-hand marketplace listings into pricing intelligence:
- Users submit product identity (brand/model) plus structured specs and subjective condition.
- The system searches multiple marketplaces.
- Listings are normalized into a consistent feature schema.
- Similarity + relevance scoring groups comparable items.
- A pricing engine computes:
  - a recommended selling price range (gross)
  - a suggested net selling price (after estimated fees/discount factors)
- Results are returned via a versioned API and computed asynchronously for scalability.

## Clean Module Responsibilities

### `packages/shared`
Typed domain models and contracts used across web/api/worker:
- request/response DTOs for analyses
- canonical representation of “product + specs + condition”
- errors and result wrappers
- interfaces (protocols) for engines/connectors/orchestrators

### `packages/normalization`
Normalization converts marketplace-specific listing data into the canonical schema:
- extract/parse specs into typed fields
- unit normalization (e.g., GB -> decimalized; inches/cm)
- text normalization (brands, models)
- returns “normalized listing features” used by downstream steps

### `packages/relevance_engine`
Relevance determines how comparable a listing is to the user’s item:
- similarity scoring on specs and categorical fields
- condition-aware adjustments
- ranking and grouping of “similar items”

### `packages/pricing_engine`
Pricing computes recommended ranges from comparable listings:
- robust aggregation (range estimation + confidence)
- optional marketplace/fee modeling (future)
- outputs gross range + suggested net price

### `packages/source_connectors`
Marketplace connectors abstract ingestion:
- fetch listings from a marketplace (future implementations)
- map marketplace payloads to an intermediate representation
- handle rate-limits/retries (future)

### `packages/search_orchestrator`
Orchestration ties everything together:
- given an analysis request, call search/connectors
- normalize listings
- compute relevance groups
- compute pricing outputs
- coordinates with the API/worker job lifecycle

## APIs & Job Flow (High Level)

1. `web` submits an analysis request to `api` via `POST /api/v1/analyses`
2. `api` validates input (typed models), stores the request in Postgres, and enqueues a Redis job
3. `worker` consumes the job, runs normalization + relevance + pricing, and stores results
4. `web` polls `GET /api/v1/analyses/:id` to show progress + recommendations

