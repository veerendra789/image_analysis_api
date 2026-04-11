import time

import fakeredis

from app.services.cache_service import get_cached_result, set_cached_result


def test_cache_set_and_get_round_trip():
    redis = fakeredis.FakeRedis(decode_responses=True)
    image_hash = "abc123"
    result = {"label": "cat", "confidence": 0.99}

    set_cached_result(redis, image_hash, result, ttl=5)

    cached = get_cached_result(redis, image_hash)
    assert cached == result

    # TTL should be positive just after setting
    ttl = redis.ttl(f"image_cache:{image_hash}")
    assert ttl == 5 or ttl > 0
