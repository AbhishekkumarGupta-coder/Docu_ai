"""Async Redis client using redis-py."""
import redis.asyncio as aioredis
from app.core.config import settings

_redis: aioredis.Redis | None = None


async def connect_redis():
    """Initialize Redis connection pool."""
    global _redis
    _redis = aioredis.from_url(
        settings.REDIS_URL,
        encoding="utf-8",
        decode_responses=True,
    )


async def close_redis():
    """Close Redis connection."""
    global _redis
    if _redis:
        await _redis.close()
        _redis = None


def get_redis() -> aioredis.Redis:
    """Get the Redis client instance."""
    if _redis is None:
        raise RuntimeError("Redis not connected. Call connect_redis() first.")
    return _redis
