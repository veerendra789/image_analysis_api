import pytest

from app.core.exceptions import RateLimitExceeded


def test_rate_limit_enforced_on_analyze_image(client, redis_client, monkeypatch):
    # Use a very small limit for the test window
    from app.services import rate_limiter

    class DummySettings:
        RATE_LIMIT_INTERVAL_SECONDS = 60
        RATE_LIMIT_MAX_REQUESTS = 2

    monkeypatch.setattr(
        rate_limiter, "get_settings", lambda: DummySettings(), raising=False
    )

    # Ensure a clean slate for this test
    redis_client.flushall()

    # First two requests should pass the rate limiter
    for _ in range(2):
        resp = client.post("/analyze-image", json={"image_data": "aGVsbG8="})
        # Body may fail validation later; we only care about rate limiting HTTP code
        assert resp.status_code in {202, 400}

    # Third request should be rate limited
    resp = client.post("/analyze-image", json={"image_data": "aGVsbG8="})
    assert resp.status_code == 429
    assert "Retry-After" in resp.headers
