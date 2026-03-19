from __future__ import annotations

import time
from typing import Any, Optional

from fastapi import APIRouter, Request, Query

from app.core.auth import require_admin
from app.core.settings import get_settings
from app.repositories.analysis_repo import list_analyses


admin_operational_router = APIRouter(dependencies=[require_admin])

SOURCES = ["sahibinden", "letgo", "dolap"]


def _parse_int(raw: Optional[str]) -> int:
    if raw is None:
        return 0
    try:
        return int(raw)
    except Exception:
        return 0


@admin_operational_router.get(
    "/connector-health",
    response_model=list[dict[str, Any]],
)
async def admin_connector_health(request: Request) -> list[dict[str, Any]]:
    settings = get_settings()
    redis = request.app.state.redis
    now = int(time.time())

    rows: list[dict[str, Any]] = []
    for source in SOURCES:
        failures_key = f"fiyatpilot:cb:{source}:failures"
        disabled_until_key = f"fiyatpilot:cb:{source}:disabled_until"
        failures_raw, disabled_until_raw = await redis.mget(
            failures_key, disabled_until_key
        )
        failures = _parse_int(failures_raw)
        disabled_until = _parse_int(disabled_until_raw)
        disabled = disabled_until > now

        rows.append(
            {
                "source": source,
                "env_enabled": getattr(settings, f"{source}_enabled", True),
                "failures": failures,
                "disabled_until": disabled_until if disabled else None,
                "circuit_breaker_disabled": disabled,
            }
        )

    return rows


@admin_operational_router.get(
    "/job-queue",
    response_model=dict[str, Any],
)
async def admin_job_queue(request: Request) -> dict[str, Any]:
    settings = get_settings()
    redis = request.app.state.redis

    queue_len = await redis.llen(settings.redis_queue_name)
    dlq_len = await redis.llen(settings.redis_dead_letter_queue_name)
    return {
        "queue_name": settings.redis_queue_name,
        "queue_length": queue_len,
        "dead_letter_queue_name": settings.redis_dead_letter_queue_name,
        "dead_letter_queue_length": dlq_len,
    }


@admin_operational_router.get(
    "/recent-analysis-runs",
    response_model=list[dict[str, Any]],
)
async def admin_recent_analysis_runs(
    request: Request,
    limit: int = Query(default=20, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
) -> list[dict[str, Any]]:
    pool = request.app.state.db_pool
    items = await list_analyses(pool=pool, limit=limit, offset=offset)
    return [i.model_dump(mode="json") for i in items]


@admin_operational_router.get(
    "/error-logs",
    response_model=list[dict[str, Any]],
)
async def admin_error_logs(
    request: Request,
    limit: int = Query(default=30, ge=1, le=100),
) -> list[dict[str, Any]]:
    pool = request.app.state.db_pool

    errors = await pool.fetch(
        """
        SELECT id, created_at, analysis_id, job_attempt, stage, error_message
        FROM analysis_job_errors
        ORDER BY created_at DESC
        LIMIT $1
        """,
        limit,
    )

    dead_letters = await pool.fetch(
        """
        SELECT id, created_at, analysis_id, job_attempt, payload_json, error_message
        FROM analysis_dead_letters
        ORDER BY created_at DESC
        LIMIT $1
        """,
        limit,
    )

    out: list[dict[str, Any]] = []
    for e in errors:
        out.append(
            {
                "type": "job_error",
                "id": e["id"],
                "created_at": e["created_at"].isoformat(),
                "analysis_id": e["analysis_id"],
                "job_attempt": e["job_attempt"],
                "stage": e["stage"],
                "error_message": e["error_message"],
            }
        )

    for d in dead_letters:
        out.append(
            {
                "type": "dead_letter",
                "id": d["id"],
                "created_at": d["created_at"].isoformat(),
                "analysis_id": d["analysis_id"],
                "job_attempt": d["job_attempt"],
                "payload": d["payload_json"],
                "error_message": d["error_message"],
            }
        )

    # newest first
    out.sort(key=lambda x: x.get("created_at"), reverse=True)
    return out[:limit]

