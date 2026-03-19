import asyncio
import logging

from uuid import UUID

import json

from worker.db import (
    create_db_pool,
    ensure_schema,
    get_analysis_request_json,
    insert_analysis_dead_letter,
    insert_analysis_job_error,
    update_analysis_status,
)
from worker.pipelines.analysis_pipeline import run_analysis_pipeline
from worker.config import get_settings
from worker.queues.redis_queue import RedisQueue
from worker.logging import setup_logging
from fiyatpilot_shared.models.analysis import AnalysisStatus


async def run_worker() -> None:
    settings = get_settings()

    setup_logging(settings.worker_log_level)

    logger = logging.getLogger("worker")
    logger.info(
        "Worker starting app=%s version=%s",
        settings.app_name,
        settings.app_version,
    )

    pool = await create_db_pool(database_url=settings.database_url)
    await ensure_schema(pool)

    import redis.asyncio as redis

    redis_client = redis.from_url(settings.redis_url, decode_responses=True)

    queue = RedisQueue(
        redis_url=settings.redis_url,
        queue_name=settings.redis_queue_name,
    )
    await queue.start()

    try:
        while True:
            payload = await queue.pop_job(timeout_seconds=5)
            if payload is None:
                continue

            job_type = payload.get("job_type")
            if job_type == "analysis":
                analysis_id = UUID(payload["analysis_id"])
                attempt = int(payload.get("attempt") or 0)
                request_json = await get_analysis_request_json(pool, analysis_id=analysis_id)
                try:
                    await run_analysis_pipeline(
                        pool=pool,
                        analysis_id=analysis_id,
                        request_json=request_json,
                        worker_settings=settings,
                        redis_client=redis_client,
                    )
                except Exception as e:
                    stage = getattr(e, "stage", None)
                    error_message = str(e)
                    logger.error(
                        "analysis_job_failed",
                        extra={
                            "analysis_id": str(analysis_id),
                            "job_attempt": attempt,
                            "stage": stage,
                        },
                    )
                    await insert_analysis_job_error(
                        pool,
                        analysis_id=analysis_id,
                        job_attempt=attempt,
                        stage=stage,
                        error_message=error_message,
                    )

                    if attempt < settings.analysis_max_retries:
                        next_attempt = attempt + 1
                        await asyncio.sleep(
                            settings.analysis_retry_backoff_seconds
                            * (attempt + 1)
                        )

                        # Move analysis back to queued state.
                        await update_analysis_status(
                            pool,
                            analysis_id=analysis_id,
                            status=AnalysisStatus.queued,
                            result_json=None,
                            error_message=None,
                        )

                        # Re-enqueue with incremented attempt.
                        payload_retry = dict(payload)
                        payload_retry["attempt"] = next_attempt
                        await redis_client.lpush(
                            settings.redis_queue_name, json.dumps(payload_retry)
                        )
                        continue

                    # Dead-letter after max retries.
                    await update_analysis_status(
                        pool,
                        analysis_id=analysis_id,
                        status=AnalysisStatus.failed,
                        result_json=None,
                        error_message=error_message,
                    )

                    await insert_analysis_dead_letter(
                        pool,
                        analysis_id=analysis_id,
                        job_attempt=attempt,
                        payload=payload,
                        error_message=error_message,
                    )
                    await redis_client.lpush(
                        settings.redis_dead_letter_queue_name,
                        json.dumps(payload),
                    )
                continue

            logger.warning("Unknown job payload: %s", payload)
    finally:
        await queue.close()
        await pool.close()


def main() -> None:
    asyncio.run(run_worker())


if __name__ == "__main__":
    main()

