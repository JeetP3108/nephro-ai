"""Health and readiness endpoint tests."""

from fastapi.testclient import TestClient


def test_health_returns_ok(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "NephroAI"
    assert response.headers["X-Request-ID"]


def test_ready_reports_database_and_adapter(client: TestClient) -> None:
    response = client.get("/ready")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ready"
    assert payload["database"] is True
    assert payload["model_adapter"] is True
    assert payload["adapter_mode"] == "demo"
    assert payload["research_only"] is True


def test_api_v1_health_aliases_match_root_probes(client: TestClient) -> None:
    health = client.get("/api/v1/health")
    ready = client.get("/api/v1/ready")
    assert health.status_code == 200
    assert health.json() == client.get("/health").json()
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"
    assert ready.json()["adapter_mode"] == "demo"
    assert health.headers["X-Request-ID"]
    assert ready.headers["X-Request-ID"]
