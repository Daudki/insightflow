"""Redis caching service with SQLite fallback for development."""
import json
from typing import Optional, Any
from app.config.settings import settings


class CacheService:
    """Simple caching layer. Uses Redis if available, falls back to in-memory dict."""

    _instance = None
    _memory_cache = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._redis = None
            if settings.CACHE_ENABLED:
                try:
                    import redis
                    cls._instance._redis = redis.from_url(settings.REDIS_URL)
                    cls._instance._redis.ping()
                except Exception:
                    cls._instance._redis = None
        return cls._instance

    def get(self, key: str) -> Optional[Any]:
        """Retrieve a cached value by key."""
        try:
            if self._redis:
                value = self._redis.get(key)
                return json.loads(value) if value else None
            return self._memory_cache.get(key)
        except Exception:
            return None

    def set(self, key: str, value: Any, expire: int = 300) -> None:
        """Store a value in cache with optional TTL in seconds."""
        try:
            if self._redis:
                self._redis.setex(key, expire, json.dumps(value))
            else:
                self._memory_cache[key] = value
        except Exception:
            pass

    def delete(self, key: str) -> None:
        """Remove a key from cache."""
        try:
            if self._redis:
                self._redis.delete(key)
            elif key in self._memory_cache:
                del self._memory_cache[key]
        except Exception:
            pass

    def clear(self) -> None:
        """Clear all cached data."""
        try:
            if self._redis:
                self._redis.flushdb()
            else:
                self._memory_cache.clear()
        except Exception:
            pass


cache = CacheService()