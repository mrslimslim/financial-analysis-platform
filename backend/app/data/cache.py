"""Redis-backed cache with configurable TTL per data type."""

from __future__ import annotations

import json
import logging
from typing import Any

import redis.asyncio as redis

from app.config import get_settings

logger = logging.getLogger(__name__)

# Map logical data types to settings TTL field names
_TTL_MAP = {
    "quotes": "cache_ttl_quotes",
    "ohlcv": "cache_ttl_ohlcv",
    "macro": "cache_ttl_macro",
    "news": "cache_ttl_news",
}


class RedisCache:
    """Async Redis cache wrapper with per-type TTL support."""

    def __init__(self) -> None:
        self._client: redis.Redis | None = None
        self._settings = get_settings()

    async def connect(self) -> None:
        """Initialise the Redis connection pool."""
        self._client = redis.from_url(
            self._settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
            socket_connect_timeout=5,
            retry_on_timeout=True,
        )
        try:
            await self._client.ping()
            logger.info("Redis connection established")
        except redis.ConnectionError:
            logger.warning("Redis unavailable – cache disabled, falling back to passthrough")
            self._client = None

    async def close(self) -> None:
        """Close the Redis connection pool."""
        if self._client:
            await self._client.aclose()
            logger.info("Redis connection closed")

    def _resolve_ttl(self, data_type: str | None) -> int:
        """Resolve TTL in seconds for a given data type."""
        if data_type and data_type in _TTL_MAP:
            return getattr(self._settings, _TTL_MAP[data_type])
        return self._settings.cache_ttl_default

    @staticmethod
    def _make_key(namespace: str, key: str) -> str:
        return f"fap:{namespace}:{key}"

    async def get(self, namespace: str, key: str) -> Any | None:
        """Retrieve a cached value, returning None on miss or if Redis is down."""
        if not self._client:
            return None
        full_key = self._make_key(namespace, key)
        try:
            raw = await self._client.get(full_key)
            if raw is None:
                return None
            return json.loads(raw)
        except Exception:
            logger.exception("Cache GET error for %s", full_key)
            return None

    async def set(
        self,
        namespace: str,
        key: str,
        value: Any,
        data_type: str | None = None,
        ttl: int | None = None,
    ) -> None:
        """Store a value with TTL. *data_type* selects a preconfigured TTL."""
        if not self._client:
            return
        full_key = self._make_key(namespace, key)
        resolved_ttl = ttl if ttl is not None else self._resolve_ttl(data_type)
        try:
            await self._client.setex(full_key, resolved_ttl, json.dumps(value, default=str))
        except Exception:
            logger.exception("Cache SET error for %s", full_key)

    async def delete(self, namespace: str, key: str) -> None:
        """Remove a cached key."""
        if not self._client:
            return
        try:
            await self._client.delete(self._make_key(namespace, key))
        except Exception:
            logger.exception("Cache DELETE error")

    async def flush_namespace(self, namespace: str) -> int:
        """Delete all keys in a namespace. Returns count of deleted keys."""
        if not self._client:
            return 0
        pattern = self._make_key(namespace, "*")
        deleted = 0
        try:
            async for key in self._client.scan_iter(match=pattern, count=200):
                await self._client.delete(key)
                deleted += 1
        except Exception:
            logger.exception("Cache flush error for namespace %s", namespace)
        return deleted


# Module-level singleton
cache = RedisCache()
