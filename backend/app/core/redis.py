import json
import logging
from typing import Any

import redis.asyncio as aioredis

from app.core.config import settings

logger = logging.getLogger(__name__)


class RedisManager:
    """Async Redis connection wrapper with Pub/Sub and distributed helpers."""

    def __init__(self) -> None:
        self._client: aioredis.Redis | None = None

    async def connect(self) -> aioredis.Redis:
        if self._client is None:
            self._client = aioredis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=5,
                health_check_interval=30,
            )
        return self._client

    @property
    def client(self) -> aioredis.Redis:
        if self._client is None:
            raise RuntimeError("Redis client is not initialized. Call connect() first.")
        return self._client

    async def ping(self) -> bool:
        try:
            client = await self.connect()
            return bool(await client.ping())
        except Exception as exc:
            logger.warning("Redis ping failed: %s", exc)
            return False

    async def publish_event(self, match_id: str, event: dict[str, Any]) -> None:
        """Publish a JSON-encoded event to a match Pub/Sub channel."""
        client = await self.connect()
        await client.publish(settings.match_channel(match_id), json.dumps(event, default=str))

    async def enqueue_commentary(self, payload: dict[str, Any]) -> None:
        """Push a ball commentary job onto the Redis worker queue."""
        client = await self.connect()
        await client.rpush(settings.REDIS_COMMENTARY_QUEUE, json.dumps(payload, default=str))

    async def publish_ball_bundle(
        self,
        match_id: str,
        *,
        ball_event: dict[str, Any] | None = None,
        extra_events: list[dict[str, Any]] | None = None,
        commentary_job: dict[str, Any] | None = None,
    ) -> None:
        """Send live ball broadcast, optional follow-up events, and commentary job in one Redis pipeline."""
        client = await self.connect()
        channel = settings.match_channel(match_id)
        async with client.pipeline(transaction=False) as pipe:
            if ball_event is not None:
                pipe.publish(channel, json.dumps(ball_event, default=str))
            if extra_events:
                for evt in extra_events:
                    pipe.publish(channel, json.dumps(evt, default=str))
            if commentary_job is not None:
                pipe.rpush(settings.REDIS_COMMENTARY_QUEUE, json.dumps(commentary_job, default=str))
            await pipe.execute()

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None


redis_manager = RedisManager()


async def get_redis() -> aioredis.Redis:
    return await redis_manager.connect()
