"""Job status management service backed by Redis.

Besides the core status and result, this module also tracks whether a
given job was fulfilled directly from the cache.
"""

from typing import Any, Dict, Optional

from redis import Redis

from app.core.constants import JobStatus
from app.core.exceptions import JobNotFoundError
from app.utils.serialization import dumps, loads


def _status_key(job_id: str) -> str:
	return f"job:{job_id}:status"


def _result_key(job_id: str) -> str:
	return f"job:{job_id}:result"


def _cached_hash_key(job_id: str) -> str:
	return f"job:{job_id}:cached_hash"


def _cached_flag_key(job_id: str) -> str:
	return f"job:{job_id}:cached"


def create_job(
	redis: Redis,
	job_id: str,
	image_hash: str,
	*,
	from_cache: bool = False,
	result: Optional[Dict[str, Any]] = None,
) -> None:
	"""Initialise a new job.

	If ``from_cache`` is True, the job is immediately marked as
	COMPLETED with the provided ``result`` and flagged as cached.
	Otherwise, the job starts in PENDING state.
	"""

	redis.set(_cached_hash_key(job_id), image_hash)

	if from_cache:
		redis.set(_status_key(job_id), JobStatus.COMPLETED.value)
		if result is not None:
			redis.set(_result_key(job_id), dumps(result))
		redis.set(_cached_flag_key(job_id), "1")
	else:
		redis.set(_status_key(job_id), JobStatus.PENDING.value)


def mark_processing(redis: Redis, job_id: str) -> None:
	"""Mark the job as currently being processed."""

	redis.set(_status_key(job_id), JobStatus.PROCESSING.value)


def mark_completed(redis: Redis, job_id: str, result: Dict[str, Any]) -> None:
	"""Mark the job as completed and persist its result payload."""

	redis.set(_status_key(job_id), JobStatus.COMPLETED.value)
	redis.set(_result_key(job_id), dumps(result))


def mark_failed(redis: Redis, job_id: str, error_message: str) -> None:
	"""Mark the job as failed and persist an error description."""

	redis.set(_status_key(job_id), JobStatus.FAILED.value)
	redis.set(_result_key(job_id), dumps({"error": error_message}))


def get_job_status(redis: Redis, job_id: str) -> Dict[str, Any]:
	"""Return the current status and any stored result for a job.

	The returned mapping also includes a ``cached`` boolean flag
	indicating whether the job was completed using a cached result.
	Raises JobNotFoundError if the job has never been registered.
	"""

	status = redis.get(_status_key(job_id))
	if status is None:
		raise JobNotFoundError(f"Job '{job_id}' not found")

	raw_result = redis.get(_result_key(job_id))
	result = loads(raw_result) if raw_result else None

	cached_flag = redis.get(_cached_flag_key(job_id))
	cached = cached_flag == "1"

	return {
		"job_id": job_id,
		"status": status,
		"result": result,
		"cached": cached,
	}


