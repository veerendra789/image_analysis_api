from uuid import UUID

from app.core.constants import JobStatus
from app.services.status_service import (
    create_job,
    mark_completed,
    mark_failed,
    mark_processing,
)


def test_status_endpoint_returns_completed_state(client, redis_client):
    job_id = "123e4567-e89b-12d3-a456-426614174000"

    create_job(redis_client, job_id, image_hash="hash1")
    mark_completed(redis_client, job_id, {"label": "dog", "confidence": 0.95})

    response = client.get(f"/analysis-status/{job_id}")

    assert response.status_code == 200
    body = response.json()

    assert UUID(body["job_id"]) == UUID(job_id)
    assert body["status"] == JobStatus.COMPLETED.value
    assert body["result"]["label"] == "dog"
    assert body["error"] is None
    assert body["cached"] is False


def test_status_endpoint_returns_pending_state(client, redis_client):
    job_id = "223e4567-e89b-12d3-a456-426614174000"

    create_job(redis_client, job_id, image_hash="hash2")

    response = client.get(f"/analysis-status/{job_id}")
    assert response.status_code == 200
    body = response.json()

    assert body["status"] == JobStatus.PENDING.value
    assert body["result"] is None
    assert body["error"] is None


def test_status_endpoint_returns_processing_state(client, redis_client):
    job_id = "323e4567-e89b-12d3-a456-426614174000"

    create_job(redis_client, job_id, image_hash="hash3")
    mark_processing(redis_client, job_id)

    response = client.get(f"/analysis-status/{job_id}")
    assert response.status_code == 200
    body = response.json()

    assert body["status"] == JobStatus.PROCESSING.value
    assert body["result"] is None
    assert body["error"] is None


def test_status_endpoint_returns_failed_state_with_error(client, redis_client):
    job_id = "423e4567-e89b-12d3-a456-426614174000"

    create_job(redis_client, job_id, image_hash="hash4")
    mark_failed(redis_client, job_id, "something went wrong")

    response = client.get(f"/analysis-status/{job_id}")
    assert response.status_code == 200
    body = response.json()

    assert body["status"] == JobStatus.FAILED.value
    assert body["result"] is None
    assert body["error"] == "something went wrong"
