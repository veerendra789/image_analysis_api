from uuid import uuid4

import pytest
from redis.exceptions import RedisError


def test_invalid_job_id_returns_422(client):
    # Non-UUID path parameter should yield a validation error
    response = client.get("/analysis-status/not-a-uuid")
    assert response.status_code == 422


def test_unknown_job_id_returns_404(client):
    job_id = str(uuid4())
    response = client.get(f"/analysis-status/{job_id}")
    body = response.json()
    assert response.status_code == 404
    assert "detail" in body


def test_invalid_image_data_returns_400(client):
    response = client.post("/analyze-image", json={"image_data": "not-base64"})
    body = response.json()
    assert response.status_code == 400
    assert "detail" in body


def test_redis_failure_during_rate_limit_yields_503(monkeypatch, client, redis_client):
    """Simulate a Redis failure when enforcing rate limits.

    Redis errors raised from the rate limiter are wrapped in
    ExternalServiceError and surfaced as HTTP 503 via the global
    exception handler.
    """

    def _failing_zremrangebyscore(*args, **kwargs):  # type: ignore[no-untyped-def]
        raise RedisError("boom")

    monkeypatch.setattr(redis_client, "zremrangebyscore", _failing_zremrangebyscore)

    response = client.post("/analyze-image", json={"image_data": "not-base64"})
    assert response.status_code == 503
    body = response.json()
    assert "detail" in body
