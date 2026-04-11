"""RQ queue setup helpers.

This module centralises creation of the default RQ queue used by the
application for background image analysis jobs.
"""

from rq import Queue
from redis import Redis


def create_default_queue(redis_client: Redis) -> Queue:
	"""Create the default RQ queue bound to the given Redis client."""

	return Queue("default", connection=redis_client)

