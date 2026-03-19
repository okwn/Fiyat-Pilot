# Security Checklist (Scaffold)

This checklist covers security-focused decisions for FiyatPilot as you move from scaffold -> production.

## Admin access
- [ ] Enable admin auth in production (`ADMIN_AUTH_ENABLED=true`)
- [ ] Set non-default `ADMIN_USERNAME` / `ADMIN_PASSWORD`
- [ ] Prefer secrets management (env injection, Docker secrets, vault) over committing credentials
- [ ] Add IP allowlisting or VPN/VPC restriction for admin routes (optional but recommended)

## Public API
- [ ] Keep rate limiting enabled for `POST /api/v1/analyses`
- [ ] Return clear error messages without leaking internals
- [ ] Validate and bound all input fields (min/max, string lengths, numeric ranges)

## Data protection
- [ ] Use TLS for API and DB connections (production)
- [ ] Restrict DB credentials to least privilege (separate read/write roles later)
- [ ] Consider encrypting sensitive fields at rest if you add any PII later

## Operational logging
- [ ] Ensure logs never contain plaintext credentials or secrets
- [ ] Avoid logging full request payloads if they may contain sensitive data
- [ ] Keep log retention bounded and route logs to a central system in production

## Source connectors (legal + safety)
- [ ] Do not scrape without verifying robots.txt + terms
- [ ] Implement per-source throttling and caching
- [ ] Add circuit breakers to prevent repeated failures and rate-limit abuse

## Background jobs
- [ ] Use dead-letter queues and job attempt caps
- [ ] Make job processing idempotent (so retries don’t corrupt state)
- [ ] Add monitoring/alerting on failure rates (future)

