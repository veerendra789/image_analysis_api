import fakeredis
import pytest

from app.core.exceptions import RateLimitExceeded
from app.core.config import get_settings
from app.services import rate_limiter


def test_enforce_rate_limit_raises_after_max_requests():
    redis = fakeredis.FakeRedis(decode_responses=True)
    client_id = "client-1"
    settings = get_settings()

    # Allow up to the configured maximum within the window
    for _ in range(settings.RATE_LIMIT_MAX_REQUESTS):
        rate_limiter.enforce_rate_limit(redis, client_id)

    # Next request should exceed the limit
    with pytest.raises(RateLimitExceeded) as exc_info:
        rate_limiter.enforce_rate_limit(redis, client_id)

    assert exc_info.value.retry_after > 0
