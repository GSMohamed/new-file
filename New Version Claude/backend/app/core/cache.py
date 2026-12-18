"""Caching layer: Redis-backed with in-memory fallback."""
import json
import time
from typing import Any, Optional

from app.core.config import settings


class _MemoryCache:
    def __init__(self):
        self._store: dict[str, tuple[float, Any]] = {}

    def get(self, key: str) -> Optional[Any]:
        item = self._store.get(key)
        if not item:
            return None
        expires, value = item
        if expires and expires < time.time():
            self._store.pop(key, None)
            return None
        return value

    def set(self, key: str, value: Any, ttl: int = 300):
        self._store[key] = (time.time() + ttl if ttl else 0, value)


class Cache:
    """Namespaced cache. Uses Redis if reachable, else in-process memory."""
    def __init__(self):
        self._redis = None
        try:
            import redis
            r = redis.from_url(settings.redis_url, socket_connect_timeout=1)
            r.ping()
            self._redis = r
        except Exception:
            self._mem = _MemoryCache()

    def _key(self, namespace: str, key: str) -> str:
        return f"dde:{namespace}:{key}"

    def get(self, namespace: str, key: str) -> Optional[Any]:
        k = self._key(namespace, key)
        if self._redis:
            raw = self._redis.get(k)
            return json.loads(raw) if raw else None
        return self._mem.get(k)

    def set(self, namespace: str, key: str, value: Any, ttl: int = 300):
        k = self._key(namespace, key)
        if self._redis:
            self._redis.setex(k, ttl, json.dumps(value, default=str))
        else:
            self._mem.set(k, value, ttl)


cache = Cache()