"""Background task definitions for RQ."""

import logging
from io import BytesIO
from typing import Any, Dict

from PIL import Image, UnidentifiedImageError

from app.core.exceptions import InvalidImageError
from app.db.redis import create_redis_client
from app.services.cache_service import set_cached_result
from app.services.hashing import get_image_hash
from app.services.model_service import predict
from app.services.status_service import mark_completed, mark_failed, mark_processing


logger = logging.getLogger("worker")


def analyze_image_task(job_id: str, image_bytes: bytes) -> Dict[str, Any]:
	"""RQ task that performs image classification.

	It reconstructs the image from raw bytes, runs inference via the
	model service, persists the result in Redis using the status
	service, and stores the result in the cache keyed by image hash.
	"""

	redis = create_redis_client()
	logger.info("event=job_processing_started job_id=%s", job_id)

	try:
		try:
			with Image.open(BytesIO(image_bytes)) as img:
				image = img.convert("RGB")
		except (UnidentifiedImageError, OSError) as exc:
			raise InvalidImageError("Task received invalid image bytes") from exc

		# Compute image hash so that subsequent submissions of the same
		# content can be served from cache.
		image_hash = get_image_hash(image)
		logger.info("event=image_hash_computed job_id=%s image_hash=%s", job_id, image_hash)

		result: Dict[str, Any] = predict(image)
		mark_completed(redis, job_id, result)
		logger.info("event=job_completed job_id=%s image_hash=%s", job_id, image_hash)

		# Best-effort attempt to populate the cache; failures here
		# should not cause the job itself to be marked as FAILED.
		try:
			set_cached_result(redis, image_hash, result)
			logger.info("event=cache_populated job_id=%s image_hash=%s", job_id, image_hash)
		except Exception:
			logger.warning("event=cache_write_failed job_id=%s image_hash=%s", job_id, image_hash)

		return result
	except Exception as exc:  # noqa: BLE001 - task must catch broad errors
		# Best-effort attempt to record failure before re-raising.
		logger.error("event=job_failed job_id=%s error=%s", job_id, exc)
		try:
			mark_failed(redis, job_id, str(exc))
		finally:
			raise

