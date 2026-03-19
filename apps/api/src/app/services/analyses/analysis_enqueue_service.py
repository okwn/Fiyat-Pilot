import json
from uuid import UUID

from redis.asyncio import from_url

from app.core.settings import get_settings


async def enqueue_analysis_job(*, analysis_id: UUID, attempt: int) -> None:
    settings = get_settings()
    redis = from_url(settings.redis_url, decode_responses=True)

    payload = {
        "job_type": "analysis",
        "analysis_id": str(analysis_id),
        "attempt": attempt,
    }

    await redis.lpush(settings.redis_queue_name, json.dumps(payload))
    await redis.close()

