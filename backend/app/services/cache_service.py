"""Redis caching service."""
import json
from app.core.redis import get_redis
from app.core.config import settings


async def get_cached(key: str) -> dict | None:
    """Get a cached value by key."""
    redis = get_redis()
    data = await redis.get(key)
    if data:
        return json.loads(data)
    return None


async def set_cached(key: str, value: dict, ttl: int | None = None):
    """Set a cached value with optional TTL."""
    redis = get_redis()
    ttl = ttl or settings.CACHE_TTL
    await redis.setex(key, ttl, json.dumps(value))


async def delete_cached(key: str):
    """Delete a cached value."""
    redis = get_redis()
    await redis.delete(key)


async def invalidate_pattern(pattern: str):
    """Delete all keys matching a pattern."""
    redis = get_redis()
    async for key in redis.scan_iter(match=pattern):
        await redis.delete(key)


def make_cache_key(prefix: str, *args) -> str:
    """Build a cache key from prefix and args."""
    return f"docuai:{prefix}:" + ":".join(str(a) for a in args)
