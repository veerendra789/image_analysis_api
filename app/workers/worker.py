"""RQ worker entrypoint.

This module can be used to start an RQ worker process that listens on
the default queue, using Redis configuration from the application
settings. The image classification model is eagerly loaded on startup
to avoid per-job initialisation overhead.
"""

from rq import Worker

from app.core.logging import init_logging
from app.db.queue import create_default_queue
from app.db.redis import create_redis_client
from app.services.model_service import load_model


def main() -> None:
	"""Entry point for the RQ worker process."""

	init_logging()

	# RQ must use a binary Redis connection so it can safely store and
	# retrieve pickled job payloads.
	redis = create_redis_client(decode_responses=False)
	queue = create_default_queue(redis)

	# Ensure the model weights are loaded once per worker process.
	load_model()

	worker = Worker([queue], connection=redis)
	worker.work()


if __name__ == "__main__":  # pragma: no cover - manual CLI entry
	main()

