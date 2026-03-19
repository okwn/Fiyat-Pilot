from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, status
import hashlib
import json

from app.repositories.analysis_repo import (
    create_analysis,
    get_analysis,
    list_analyses,
    update_analysis_status,
)
from app.services.analyses.analysis_enqueue_service import enqueue_analysis_job
from fiyatpilot_shared.models.analysis import (
    AnalysisCreateRequest,
    AnalysisCreateResponse,
    AnalysisGetResponse,
    AnalysisListItem,
    AnalysisStatus,
)
from app.core.settings import get_settings

analyses_router = APIRouter()


@analyses_router.post(
    "",
    response_model=AnalysisCreateResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def create_analysis_endpoint(
    payload: AnalysisCreateRequest,
    request: Request,
) -> AnalysisCreateResponse:
    pool = request.app.state.db_pool
    redis = request.app.state.redis
    settings = get_settings()

    # Rate limiting (fixed window, in Redis).
    client_ip = request.headers.get("x-forwarded-for") or (request.client.host if request.client else "unknown")
    rate_key = f"fiyatpilot:rl:analyses_create:{client_ip}"
    count = await redis.incr(rate_key)
    if count == 1:
        await redis.expire(rate_key, settings.analysis_create_rate_limit_window_seconds)
    if count > settings.analysis_create_rate_limit_max:
        ttl = await redis.ttl(rate_key)
        retry_after = max(1, int(ttl)) if ttl is not None and ttl > 0 else settings.analysis_create_rate_limit_window_seconds
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many analysis creation requests. Please retry later.",
            headers={"Retry-After": str(retry_after)},
        )

    # Cache duplicate payloads by deterministic request fingerprint.
    payload_json = payload.model_dump(mode="json")
    fingerprint = hashlib.sha256(
        json.dumps(payload_json, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    cache_key = f"fiyatpilot:analysis_cache:{fingerprint}"
    cached_id = await redis.get(cache_key)
    if cached_id:
        try:
            cached_uuid = UUID(cached_id)
            existing = await get_analysis(pool=pool, analysis_id=cached_uuid)
            if existing is not None:
                return AnalysisCreateResponse(id=existing.id, status=existing.status)
        except Exception:
            # Cache might be stale; continue with normal flow.
            pass

    analysis = await create_analysis(pool=pool, request=payload)

    try:
        await enqueue_analysis_job(analysis_id=analysis.id, attempt=0)
    except Exception as e:  # pragma: no cover (scaffold)
        await update_analysis_status(
            pool,
            analysis_id=analysis.id,
            status=AnalysisStatus.failed,
            error_message=str(e),
        )
        raise

    await redis.set(cache_key, str(analysis.id), ex=settings.analysis_cache_ttl_seconds)
    return analysis


@analyses_router.get(
    "/{analysis_id}",
    response_model=AnalysisGetResponse,
)
async def get_analysis_endpoint(
    analysis_id: UUID,
    request: Request,
) -> AnalysisGetResponse:
    pool = request.app.state.db_pool
    analysis = await get_analysis(pool=pool, analysis_id=analysis_id)
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return analysis


@analyses_router.get(
    "",
    response_model=list[AnalysisListItem],
)
async def list_analyses_endpoint(
    request: Request,
    limit: int = 20,
    offset: int = 0,
) -> list[AnalysisListItem]:
    pool = request.app.state.db_pool
    items = await list_analyses(pool=pool, limit=limit, offset=offset)
    return items

