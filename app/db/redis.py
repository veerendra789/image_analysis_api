"""Redis connection utilities.

This module exposes a small helper for creating a Redis client
configured from the application settings. The client itself uses
Redis' built-in connection pooling.
"""

from typing import Optional

from redis import Redis

from app.core.config import get_settings


def create_redis_client(*, decode_responses: bool = True) -> Redis:
	"""Create and return a Redis client based on configured settings.

	The returned instance relies on Redis' internal connection pool and
	does not perform any network operations until commands are issued.
	"""

	settings = get_settings()

	return Redis(
		host=settings.REDIS_HOST,
		port=settings.REDIS_PORT,
		db=settings.REDIS_DB,
		decode_responses=decode_responses,
	)

