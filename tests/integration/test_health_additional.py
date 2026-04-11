def test_health_contains_expected_keys(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert set(data.keys()) == {"status", "redis", "queue"}


def test_health_degraded_when_redis_unavailable(monkeypatch, client, redis_client):
    """Simulate Redis ping failure and ensure health reports degraded."""

    from app.api import routes as routes_pkg
    from app.api.routes import health as health_module

    # Monkeypatch the redis client used by the health endpoint to raise
    # when ping() is called.
    def _failing_ping(*args, **kwargs):  # type: ignore[no-untyped-def]
        raise Exception("redis down")

    redis_client.ping = _failing_ping  # type: ignore[assignment]

    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "degraded"
    assert data["redis"] == "down"
    assert data["queue"] == "down"
