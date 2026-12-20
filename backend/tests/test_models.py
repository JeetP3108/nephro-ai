"""Model registry endpoint tests."""

from uuid import UUID

from app.db.seed import DEMO_MODEL_ID
from fastapi.testclient import TestClient


def test_list_models_returns_demo_adapter(client: TestClient) -> None:
    response = client.get("/api/v1/models")
    assert response.status_code == 200
    payload = response.json()
    assert len(payload) >= 1
    demo = payload[0]
    assert demo["id"] == str(DEMO_MODEL_ID)
    assert demo["name"] == "DemoModelAdapter"
    assert demo["mode"] == "demo"
    assert demo["research_only"] is True
    assert demo["classes"] == ["Normal", "Tumor"]


def test_get_model_by_id(client: TestClient) -> None:
    response = client.get(f"/api/v1/models/{DEMO_MODEL_ID}")
    assert response.status_code == 200
    assert response.json()["adapter_type"] == "demo"


def test_get_model_missing_returns_404(client: TestClient) -> None:
    missing = UUID("00000000-0000-4000-8000-000000000099")
    response = client.get(f"/api/v1/models/{missing}")
    assert response.status_code == 404
