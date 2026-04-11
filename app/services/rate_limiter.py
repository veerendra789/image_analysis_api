"""Sliding window rate limiter service backed by Redis.

This implementation uses a Redis sorted set per client. Each request is
recorded as a unique member scored by its timestamp, and old entries are
trimmed based on the configured time window. The limit is enforced on
the number of requests that fall within the current window.
"""

import time
import uuid

from redis import Redis

from app.core.config import get_settings
from app.core.exceptions import RateLimitExceeded


def _rate_key(client_id: str) -> str:
	return f"rate:{client_id}"


def enforce_rate_limit(redis: Redis, client_id: str) -> None:
	"""Enforce a sliding-window rate limit for the given client.

	Uses a Redis sorted set keyed by ``rate:{client_id}`` where members
	are request timestamps (as floats). On each call, entries older than
	the configured window are removed, the remaining count is compared
	against the maximum allowed, and either a new timestamp is added or
	:class:`RateLimitExceeded` is raised.
	"""

	settings = get_settings()
	window = settings.RATE_LIMIT_INTERVAL_SECONDS
	max_requests = settings.RATE_LIMIT_MAX_REQUESTS

	now = time.time()
	window_start = now - window

	key = _rate_key(client_id)

	# Remove timestamps outside the current window.
	redis.zremrangebyscore(key, 0, window_start)

	# Count remaining requests in the window.
	current_count = redis.zcard(key)

	if current_count >= max_requests:
		# Compute rough retry-after in seconds (ceil of remaining
		# window). This is used for the Retry-After header.
		retry_after = int(window)
		raise RateLimitExceeded(
			f"Rate limit exceeded: max {max_requests} requests per {window} seconds",
			retry_after=retry_after,
		)

	# Record this request in the sorted set using a unique member so that
	# the cardinality accurately reflects the number of requests.
	member = f"{now}-{uuid.uuid4().hex}"
	redis.zadd(key, {member: now})
	# Ensure the key expires after the window so old clients don't
	# accumulate forever.
	redis.expire(key, window)

