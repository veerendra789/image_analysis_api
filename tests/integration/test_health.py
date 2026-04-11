def test_health_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] in {"ok", "degraded"}
    assert "redis" in data
    assert "queue" in data
