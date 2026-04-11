from io import BytesIO

import fakeredis
import pytest
from PIL import Image

from app.core.exceptions import InvalidImageError
from app.services import status_service
from app.workers.tasks import analyze_image_task


def _make_image_bytes() -> bytes:
    img = Image.new("RGB", (16, 16), color=(0, 0, 255))
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_analyze_image_task_marks_completed(monkeypatch):
    redis = fakeredis.FakeRedis(decode_responses=True)

    # Patch create_redis_client used inside the task to return our fake instance
    from app.workers import tasks as tasks_module

    monkeypatch.setattr(
        tasks_module, "create_redis_client", lambda *a, **kw: redis, raising=False
    )

    # Stub predict to avoid loading the real model
    monkeypatch.setattr(
        tasks_module, "predict", lambda img: {"label": "cat", "confidence": 0.99}
    )

    job_id = "job-1"
    image_bytes = _make_image_bytes()

    result = analyze_image_task(job_id, image_bytes)

    snapshot = status_service.get_job_status(redis, job_id)

    assert snapshot["status"] == "COMPLETED"
    assert snapshot["result"] == result


def test_analyze_image_task_invalid_bytes_mark_failed(monkeypatch):
    redis = fakeredis.FakeRedis(decode_responses=True)

    from app.workers import tasks as tasks_module

    monkeypatch.setattr(
        tasks_module, "create_redis_client", lambda *a, **kw: redis, raising=False
    )

    job_id = "job-2"

    with pytest.raises(InvalidImageError):
        analyze_image_task(job_id, b"not-an-image")

    snapshot = status_service.get_job_status(redis, job_id)
    assert snapshot["status"] == "FAILED"


def test_analyze_image_task_model_error_marks_failed(monkeypatch):
    """If the model raises an error, the job should be FAILED."""

    redis = fakeredis.FakeRedis(decode_responses=True)

    from app.workers import tasks as tasks_module

    monkeypatch.setattr(
        tasks_module, "create_redis_client", lambda *a, **kw: redis, raising=False
    )

    # Force predict to raise a runtime error to simulate model failure.
    def _failing_predict(image):  # type: ignore[no-untyped-def]
        raise RuntimeError("model boom")

    monkeypatch.setattr(tasks_module, "predict", _failing_predict)

    job_id = "job-3"
    image_bytes = _make_image_bytes()

    with pytest.raises(RuntimeError):
        analyze_image_task(job_id, image_bytes)

    snapshot = status_service.get_job_status(redis, job_id)
    assert snapshot["status"] == "FAILED"
