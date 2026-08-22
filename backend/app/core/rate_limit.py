import time
from typing import Dict, Tuple
import redis.asyncio as aioredis

from app.core.config import settings
from app.core.errors import ErrorCode, PulseForgeException

# In-memory storage for fallback: key -> (count, reset_timestamp)
_in_memory_limits: Dict[str, Tuple[int, float]] = {}
_redis_client: aioredis.Redis | None = None


def get_redis_client() -> aioredis.Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            socket_connect_timeout=2,
        )
    return _redis_client


async def check_rate_limit(
    key: str,
    max_requests: int,
    window_seconds: int = 60,
) -> None:
    """
    Проверка лимита частоты запросов.
    Выбрасывает PulseForgeException(RATE_LIMITED) при превышении.
    """
    if not settings.RATE_LIMIT_ENABLED:
        return

    full_key = f"rate_limit:{key}"
    now = time.time()

    try:
        r = get_redis_client()
        pipe = r.pipeline()
        pipe.incr(full_key)
        pipe.expire(full_key, window_seconds)
        results = await pipe.execute()
        current_count = results[0]
        if current_count > max_requests:
            raise PulseForgeException(
                code=ErrorCode.RATE_LIMITED,
                message=f"Превышен лимит запросов: максимум {max_requests} в {window_seconds}с",
                status_code=429,
                details={"retry_after_seconds": window_seconds},
            )
    except (PulseForgeException,):
        raise
    except Exception:
        # Fallback to in-memory rate limiting if Redis is temporarily unreachable
        count, reset_time = _in_memory_limits.get(full_key, (0, now + window_seconds))
        if now > reset_time:
            count = 0
            reset_time = now + window_seconds
        
        count += 1
        _in_memory_limits[full_key] = (count, reset_time)
        
        if count > max_requests:
            retry_after = max(1, int(reset_time - now))
            raise PulseForgeException(
                code=ErrorCode.RATE_LIMITED,
                message=f"Превышен лимит запросов: максимум {max_requests} в {window_seconds}с",
                status_code=429,
                details={"retry_after_seconds": retry_after},
            )
