"""Feedback endpoint tests, including foreign-key integrity."""

from app.db.seed import DEMO_MODEL_ID
from fastapi.testclient import TestClient

from tests.conftest import make_image_bytes


def _prediction_id(client: TestClient) -> str:
    response = client.post(
        "/api/v1/predict",
        files={"file": ("scan.jpg", make_image_bytes(), "image/jpeg")},
        data={"model_id": str(DEMO_MODEL_ID)},
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_create_and_list_feedback(client: TestClient) -> None:
    prediction_id = _prediction_id(client)
    created = client.post(
        "/api/v1/feedback",
        json={
            "prediction_id": prediction_id,
            "category": "requires_investigation",
            "comment": "Demo output needs a researcher look.",
        },
    )
    assert created.status_code == 201
    body = created.json()
    assert body["prediction_id"] == prediction_id
    assert body["category"] == "requires_investigation"
    assert "personally identifiable" in body["pii_warning"]

    listed = client.get("/api/v1/feedback", params={"prediction_id": prediction_id})
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["id"] == body["id"]


def test_feedback_rejects_missing_prediction(client: TestClient) -> None:
    response = client.post(
        "/api/v1/feedback",
        json={
            "prediction_id": "00000000-0000-4000-8000-000000000099",
            "category": "other_observation",
            "comment": "No matching prediction.",
        },
    )
    assert response.status_code == 404


def test_feedback_rejects_invalid_category(client: TestClient) -> None:
    prediction_id = _prediction_id(client)
    response = client.post(
        "/api/v1/feedback",
        json={
            "prediction_id": prediction_id,
            "category": "clinical_diagnosis",
            "comment": "Invalid category.",
        },
    )
    assert response.status_code == 422


def test_feedback_rejects_overlong_comment(client: TestClient) -> None:
    prediction_id = _prediction_id(client)
    response = client.post(
        "/api/v1/feedback",
        json={
            "prediction_id": prediction_id,
            "category": "usability_issue",
            "comment": "x" * 201,
        },
    )
    assert response.status_code == 422
