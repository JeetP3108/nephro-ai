"""Prediction listing, filtering, and pagination tests."""

from app.db.seed import DEMO_MODEL_ID
from fastapi.testclient import TestClient

from tests.conftest import make_image_bytes


def _create_prediction(client: TestClient, color: tuple[int, int, int], threshold: str) -> dict:
    response = client.post(
        "/api/v1/predict",
        files={"file": ("scan.jpg", make_image_bytes(color=color), "image/jpeg")},
        data={"model_id": str(DEMO_MODEL_ID), "threshold": threshold},
    )
    assert response.status_code == 201
    return response.json()


def test_list_predictions_pagination_and_filters(client: TestClient) -> None:
    first = _create_prediction(client, (10, 20, 30), "0.0")
    second = _create_prediction(client, (40, 50, 60), "1.0")
    _create_prediction(client, (70, 80, 90), "0.0")

    page_one = client.get("/api/v1/predictions", params={"page": 1, "page_size": 2})
    assert page_one.status_code == 200
    payload = page_one.json()
    assert payload["total"] == 3
    assert payload["page"] == 1
    assert payload["page_size"] == 2
    assert len(payload["items"]) == 2

    page_two = client.get("/api/v1/predictions", params={"page": 2, "page_size": 2})
    assert page_two.status_code == 200
    assert len(page_two.json()["items"]) == 1

    filtered = client.get(
        "/api/v1/predictions",
        params={"review_status": "requires_research_review"},
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] >= 1
    assert all(
        item["review_status"] == "requires_research_review" for item in filtered.json()["items"]
    )

    by_model = client.get("/api/v1/predictions", params={"model_id": str(DEMO_MODEL_ID)})
    assert by_model.status_code == 200
    assert by_model.json()["total"] == 3

    detail = client.get(f"/api/v1/predictions/{first['id']}")
    assert detail.status_code == 200
    assert detail.json()["id"] == first["id"]
    assert second["id"] != first["id"]


def test_get_prediction_missing_returns_404(client: TestClient) -> None:
    response = client.get("/api/v1/predictions/00000000-0000-4000-8000-000000000099")
    assert response.status_code == 404
