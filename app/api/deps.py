from functools import lru_cache

from fastapi import Depends, Request
from redis import Redis
from redis.exceptions import RedisError
from rq import Queue

from app.core.config import Settings, get_settings
from app.core.exceptions import ExternalServiceError
from app.db.queue import create_default_queue
from app.db.redis import create_redis_client
from app.services.rate_limiter import enforce_rate_limit


@lru_cache()
def get_app_settings() -> Settings:
    """Dependency wrapper around get_settings for use in routes."""

    return get_settings()


@lru_cache()
def get_redis_client() -> Redis:
    """Provide a process-wide Redis client instance.

    Using an LRU cache here avoids repeatedly constructing client
    instances while still relying on Redis' internal connection pool.
    """

    return create_redis_client()


@lru_cache()
def get_rq_queue() -> Queue:
    """Provide the default RQ queue instance backed by Redis."""

    # RQ expects a binary Redis connection (``decode_responses=False``)
    # so that it can safely store and retrieve pickled job payloads.
    redis_client = create_redis_client(decode_responses=False)
    return create_default_queue(redis_client)


def rate_limiter_dependency(
    request: Request,
    redis: Redis = Depends(get_redis_client),
    settings: Settings = Depends(get_app_settings),
) -> None:
    """FastAPI dependency that enforces per-client rate limits.

    Currently uses the remote address (``request.client.host``) as the
    client identifier. This can be extended later to support API keys
    or authenticated user IDs.
    """

    client_ip = request.client.host if request.client else "unknown"
    # settings are injected for future extensions; currently the core
    # limits are read inside the rate limiter from global settings.
    _ = settings  # avoid linter warnings for unused variable

    try:
        enforce_rate_limit(redis, client_ip)
    except RedisError as exc:
        # Map Redis connectivity issues to a service-unavailable style
        # error without leaking low-level details.
        raise ExternalServiceError("Redis is unavailable") from exc


