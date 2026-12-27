import logging
import time
import uuid

from fastapi import HTTPException, status

from app.core.config import settings
from app.core.redis import redis_manager
from app.services.ai_service import ai_service

logger = logging.getLogger(__name__)

# Atomic sliding-window rate limiter executed inside Redis via Lua.
SLIDING_WINDOW_LUA = """
local key = KEYS[1]
local now = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local max_requests = tonumber(ARGV[3])
local member = ARGV[4]

redis.call('ZREMRANGEBYSCORE', key, '-inf', now - window)
local current = redis.call('ZCARD', key)
if current >= max_requests then
  local oldest = redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')
  local retry_after = window
  if #oldest == 2 then
    retry_after = math.max(1, math.ceil((tonumber(oldest[2]) + window) - now))
  end
  return {0, current, retry_after}
end

redis.call('ZADD', key, now, member)
redis.call('EXPIRE', key, math.ceil(window) + 2)
return {1, current + 1, 0}
"""


async def enforce_chat_rate_limit(user_id: uuid.UUID) -> None:
    """
    Distributed Redis rate limit: max 5 messages per 10 seconds per user.
    Raises HTTP 429 if exceeded.
    """
    max_msgs = settings.CHAT_RATE_LIMIT_MAX
    window_secs = settings.CHAT_RATE_LIMIT_WINDOW_SECONDS
    key = f"krikbuzz:ratelimit:chat:{user_id}"
    now = time.time()
    member = f"{now}:{uuid.uuid4().hex}"

    try:
        client = await redis_manager.connect()
        result = await client.eval(
            SLIDING_WINDOW_LUA,
            1,
            key,
            str(now),
            str(window_secs),
            str(max_msgs),
            member,
        )
        allowed = int(result[0]) == 1
        retry_after = int(result[2]) if len(result) > 2 else window_secs
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded: maximum {max_msgs} messages every {window_secs} seconds.",
                headers={"Retry-After": str(retry_after)},
            )
    except HTTPException:
        raise
    except Exception as exc:
        logger.warning("Redis rate limiter unavailable, allowing request cautiously: %s", exc)


async def moderate_message_or_raise(message: str) -> str:
    """
    Run Gemini + local moderation.
    Raises HTTP 422 for abusive/disallowed messages.
    Returns moderation_source ('gemini' or 'local').
    """
    allowed, source, reason = await ai_service.moderate_chat_message(message)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=reason or "Message blocked by moderation.",
        )
    return source
