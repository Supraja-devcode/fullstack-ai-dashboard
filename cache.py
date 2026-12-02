"""Caching layer (sample project).

Cache-aside: the backend checks the cache first; on a miss it queries
the database and stores the result with a TTL. Redis is used when
REDIS_URL is set; otherwise an in-memory TTL cache with the same
interface is used, so the app runs with no extra services.
"""
import os
import time

REDIS_URL = os.getenv("REDIS_URL", "")


class MemoryCache:
    """In-memory TTL cache — same get/set interface as the Redis path."""

    def __init__(self):
        self._store: dict[str, tuple[float, object]] = {}

    def get(self, key: str):
        entry = self._store.get(key)
        if entry is None:
            return None
        expires_at, value = entry
        if time.time() > expires_at:
            del self._store[key]
            return None
        return value

    def set(self, key: str, value, ttl: int = 60) -> None:
        self._store[key] = (time.time() + ttl, value)


def get_cache():
    """Return a cache object. Redis if REDIS_URL is set and the `redis`
    package is importable, otherwise the in-memory fallback."""
    if REDIS_URL:
        try:
            import redis  # type: ignore
            client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
            client.ping()
            return RedisCache(client)
        except Exception:
            pass  # fall through to the in-memory cache
    return MemoryCache()


class RedisCache:
    """Thin wrapper so Redis looks like MemoryCache (get/set with TTL)."""

    def __init__(self, client):
        self.client = client

    def get(self, key: str):
        import json
        raw = self.client.get(key)
        return json.loads(raw) if raw else None

    def set(self, key: str, value, ttl: int = 60) -> None:
        import json
        self.client.setex(key, ttl, json.dumps(value))


def cached(cache, key: str, ttl: int, loader):
    """Cache-aside helper: return the cached value, or load + store it."""
    value = cache.get(key)
    if value is not None:
        return value, True  # (value, was_cached)
    value = loader()
    cache.set(key, value, ttl=ttl)
    return value, False
