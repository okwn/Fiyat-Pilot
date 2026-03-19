# Request Lifecycle (Analyses)

This doc describes the end-to-end flow for the core dashboard “analysis” feature:
`POST /api/v1/analyses` -> worker pipeline -> `GET /api/v1/analyses/:id`.

## 1. Dashboard submits a request
1. The user fills the analysis form (specs + condition signals).
2. The web app validates inputs client-side (zod) and sends a `AnalysisCreateRequest` payload to:
   - `POST /api/v1/analyses`

## 2. API persists the request (PostgreSQL)
1. FastAPI validates the payload using the shared typed model.
2. The API creates a new row in PostgreSQL (`analyses` table):
   - `status = "queued"`
   - `request_json = payload as jsonb`
3. The API enqueues the job id into Redis as:
   - `{"job_type":"analysis","analysis_id":"..."}` on the shared list queue.

The API returns immediately:
- `202 Accepted` with `{ id, status }`.

## 3. Worker consumes and updates pipeline states (Redis + PostgreSQL)
1. The worker blocks on the Redis list and pops jobs.
2. For `job_type="analysis"`, the worker:
   - sets `status = "collecting_listings"`
   - runs listing collection (mocked in this scaffold; later via real connectors)
   - sets `status = "normalizing"`
   - normalizes listing payloads into a canonical feature schema (planned module: `packages/normalization`)
   - sets `status = "scoring"`
   - ranks comparable listings + estimates pricing range (planned modules: `relevance_engine`, `pricing_engine`)
   - sets `status = "completed"`
   - writes `result_json` (prices, confidence, explanation) into PostgreSQL.

If a processing error occurs, the worker sets:
- `status = "failed"`
- `error_message` with a safe, user-facing message.

## 4. Dashboard polls for the result
1. After submission, the UI navigates to `/dashboard/analyses/:id`.
2. The page polls:
   - `GET /api/v1/analyses/:id`
3. While `status` is one of:
   - `queued`, `collecting_listings`, `normalizing`, `scoring`
   the UI shows “analysis in progress” and pipeline steps.
4. When `status="completed"`, the UI renders:
   - quick sale price
   - market price
   - premium clean price
   - confidence score
   - explanation block
5. When `status="failed"`, the UI shows the error message and provides a clear retry path (future).

## 5. Planned evolution
- Replace the mock listing collection with `packages/source_connectors`.
- Replace pricing heuristic with `packages/search_orchestrator` + `packages/pricing_engine`.
- Add migrations (Alembic) and job result persistence beyond `result_json` when needed.


