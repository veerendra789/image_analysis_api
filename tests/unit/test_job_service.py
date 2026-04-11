import fakeredis
import pytest

from app.core.constants import JobStatus
from app.services.job_service import enqueue_analysis_job
from app.workers.tasks import analyze_image_task


class DummyQueue:
    def __init__(self) -> None:
        self.calls = []

    def enqueue(self, func, *args, **kwargs):  # type: ignore[no-untyped-def]
        self.calls.append((func, args, kwargs))


@pytest.mark.asyncio
async def test_enqueue_analysis_job_queues_task_with_bytes():
    redis = fakeredis.FakeRedis(decode_responses=True)
    queue = DummyQueue()

    image_hash = "hash-123"
    image_bytes = b"image-bytes-123"

    job_id = await enqueue_analysis_job(image_hash, image_bytes, redis, queue)

    # A single job should have been enqueued
    assert len(queue.calls) == 1
    func, args, kwargs = queue.calls[0]

    # The correct task function and parameters should be passed to RQ
    assert func is analyze_image_task
    assert args[0] == job_id
    assert args[1] == image_bytes

    # Job should start in PENDING state in Redis
    status_key = f"job:{job_id}:status"
    assert redis.get(status_key) == JobStatus.PENDING.value
