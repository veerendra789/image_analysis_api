"""Redis-backed caching service for analysis results."""

import logging
from typing import Any, Dict, Optional

from redis import Redis

from app.core.config import get_settings
from app.utils.serialization import dumps, loads


logger = logging.getLogger("cache")


def _cache_key(image_hash: str) -> str:
	return f"image_cache:{image_hash}"


def get_cached_result(redis: Redis, image_hash: str) -> Optional[Dict[str, Any]]:
	"""Return a cached analysis result for the given image hash, if any."""

	raw = redis.get(_cache_key(image_hash))
	if raw is None:
		logger.info("event=cache_miss image_hash=%s", image_hash)
		return None

	logger.info("event=cache_hit image_hash=%s", image_hash)
	return loads(raw)


def set_cached_result(
	redis: Redis,
	image_hash: str,
	result: Dict[str, Any],
	ttl: Optional[int] = None,
) -> None:
	"""Store an analysis result in the cache with an optional TTL."""

	settings = get_settings()
	effective_ttl = ttl if ttl is not None else settings.CACHE_TTL_SECONDS

	redis.setex(_cache_key(image_hash), effective_ttl, dumps(result))
	logger.info("event=cache_set image_hash=%s ttl=%s", image_hash, effective_ttl)

