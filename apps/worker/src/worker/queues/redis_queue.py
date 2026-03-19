import json
from typing import Any, Optional

import redis.asyncio as redis


class RedisQueue:
    def __init__(self, *, redis_url: str, queue_name: str) -> None:
        self._redis_url = redis_url
        self._queue_name = queue_name
        self._client: Optional[redis.Redis] = None

    async def start(self) -> None:
        self._client = redis.from_url(self._redis_url, decode_responses=True)

    async def close(self) -> None:
        if self._client is not None:
            await self._client.close()
            self._client = None

    async def pop_job(self, *, timeout_seconds: int = 5) -> Optional[dict[str, Any]]:
        if self._client is None:
            raise RuntimeError("RedisQueue.start() must be called first")

        result = await self._client.blpop(self._queue_name, timeout=timeout_seconds)
        if result is None:
            return None

        _, raw_item = result
        payload = json.loads(raw_item)
        return payload

