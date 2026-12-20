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
