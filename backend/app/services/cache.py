"""Cache service.

Wraps redis-py with a null-object fallback: if `REDIS_URL` is empty (e.g.
local dev without a Redis container), every call becomes a no-op so the
rest of the code stays the same.
"""
from __future__ import annotations

import json
import logging
from typing import Any, Optional

import redis
from pydantic import BaseModel

from app.config import get_settings

logger = logging.getLogger(__name__)


class Cache:
    def __init__(self) -> None:
        s = get_settings()
        self._ttl = s.cache_ttl_seconds
        self._client: Optional[redis.Redis] = None
        if s.cache_enabled:
            try:
                self._client = redis.from_url(
                    s.redis_url,
                    decode_responses=True,
                    socket_connect_timeout=2,
                    socket_timeout=2,
                )
                self._client.ping()
                logger.info("Redis cache enabled")
            except Exception as exc:  # noqa: BLE001 — never fail boot over cache
                logger.warning("Redis unavailable, cache disabled: %s", exc)
                self._client = None
        else:
            logger.info("Redis URL not set, cache disabled")

    @property
    def enabled(self) -> bool:
        return self._client is not None

    def get_json(self, key: str) -> Optional[Any]:
        if not self._client:
            return None
        try:
            raw = self._client.get(key)
        except redis.RedisError as exc:
            logger.warning("Cache GET failed for %s: %s", key, exc)
            return None
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            logger.warning("Cache value for %s is not valid JSON; deleting", key)
            try:
                self._client.delete(key)
            except redis.RedisError:
                pass
            return None

    def set_json(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        if not self._client:
            return
        if isinstance(value, BaseModel):
            payload = value.model_dump_json()
        else:
            payload = json.dumps(value, ensure_ascii=False)
        try:
            self._client.set(key, payload, ex=ttl or self._ttl)
        except redis.RedisError as exc:
            logger.warning("Cache SET failed for %s: %s", key, exc)


_cache_instance: Optional[Cache] = None


def get_cache() -> Cache:
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = Cache()
    return _cache_instance
