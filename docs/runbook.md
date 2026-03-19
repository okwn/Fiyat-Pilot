# Runbook (Local + Production)

This runbook covers how to operate FiyatPilot from scaffold through production.

## Local development (Docker Compose)

### 1) Configure environment
- Copy `./.env.example` to `./.env`
- Ensure admin auth values are set if you want to access `/dashboard/admin`

### 2) Start services
- `docker compose up --build`

### 3) Verify health
- API live: `GET http://localhost:8000/api/health/live`
- API ready: `GET http://localhost:8000/api/health/ready`

### 4) Use the app
- Dashboard UI: `http://localhost:3000/dashboard`
- Create an analysis and wait until it completes.
- On an empty database, the API seeds demo analyses automatically (configurable via `DEMO_SEED_ENABLED`).

## Operational controls

### Admin auth
- Admin UI and admin API routes require Basic Auth.
- Default local credentials (scaffold): `admin/admin` (override via env).

### Admin page
- `http://localhost:3000/dashboard/admin`
- Shows:
  - connector health (circuit breaker state)
  - job queue length + dead-letter queue length
  - recent analysis runs
  - error logs

## Background worker behavior

- Worker consumes analysis jobs from `REDIS_QUEUE_NAME`.
- If a job fails:
  - it is retried up to `ANALYSIS_MAX_RETRIES`
  - failures are recorded in `analysis_job_errors`
  - after max retries, it is moved to the Redis dead-letter queue and recorded in `analysis_dead_letters`

## Circuit breaker behavior

- On connector failures, the worker increments per-source failure counters in Redis.
- Once `CIRCUIT_BREAKER_FAILURE_THRESHOLD` is reached, the connector is disabled for `CIRCUIT_BREAKER_COOLDOWN_SECONDS`.
- Admin connector health endpoint exposes:
  - current failure count
  - disabled_until timestamp (if disabled)

## Caching behavior (duplicate requests)

- `POST /api/v1/analyses` computes a deterministic fingerprint from the request payload.
- If the same request is seen again within `ANALYSIS_CACHE_TTL_SECONDS`,
  the API returns the existing analysis id instead of enqueuing a new job.

## Production checklist (before going live)

1. Replace scaffold connectors with validated live integrations
2. Ensure connector rate limits + caching are properly enforced
3. Deploy centralized logging + monitoring/alerting for:
   - job failure rate
   - dead-letter counts
   - circuit breaker activations
4. Add database migrations (e.g., Alembic) for schema evolution

