"""Job enqueueing and tracking service."""

import logging
import uuid
from typing import Any

from redis import Redis
from rq import Queue

from app.services.cache_service import get_cached_result, set_cached_result
from app.services.status_service import create_job
from app.workers.tasks import analyze_image_task


logger = logging.getLogger("jobs")


async def enqueue_analysis_job(
		image_hash: str,
		image_bytes: bytes,
		redis: Redis,
		queue: Queue,
) -> str:
		"""Create a job for analyzing an image, using cache when possible.

		- If a cached result exists for ``image_hash``, a new job ID is
			created and immediately marked as COMPLETED with ``cached=True``.
		- Otherwise, a new job is created in PENDING state and an RQ task
			is enqueued for asynchronous processing.
		"""

		job_id = str(uuid.uuid4())
		logger.info("event=job_enqueue_requested job_id=%s image_hash=%s", job_id, image_hash)

		cached_result = get_cached_result(redis, image_hash)
		if cached_result is not None:
				# Record a synthetic job fulfilled from cache; also ensure the
				# cache entry's TTL is refreshed.
				create_job(redis, job_id, image_hash, from_cache=True, result=cached_result)
				set_cached_result(redis, image_hash, cached_result)
				logger.info(
					"event=job_fulfilled_from_cache job_id=%s image_hash=%s", job_id, image_hash
				)
				return job_id

		# No cache hit: create a new job and enqueue work.
		create_job(redis, job_id, image_hash)
		queue.enqueue(analyze_image_task, job_id, image_bytes)
		logger.info("event=job_enqueued job_id=%s image_hash=%s", job_id, image_hash)

		return job_id

