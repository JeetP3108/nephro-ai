"""Predict API Grad-CAM contract in Demo Mode."""

from app.db.seed import DEMO_MODEL_ID
from fastapi.testclient import TestClient

from tests.conftest import make_image_bytes


def test_predict_defaults_gradcam_off(client: TestClient) -> None:
    response = client.post(
        "/api/v1/predict",
        files={"file": ("scan.jpg", make_image_bytes(), "image/jpeg")},
        data={"model_id": str(DEMO_MODEL_ID), "threshold": "0.5"},
    )
    assert response.status_code == 201
    payload = response.json()
    assert payload["include_gradcam"] is False
    assert payload["gradcam"] is None
    assert payload["gradcam_notice"] is None


def test_demo_mode_gradcam_request_is_honest(client: TestClient) -> None:
    response = client.post(
        "/api/v1/predict",
        files={"file": ("scan.jpg", make_image_bytes(), "image/jpeg")},
        data={
            "model_id": str(DEMO_MODEL_ID),
            "threshold": "0.5",
            "include_gradcam": "true",
        },
    )
    assert response.status_code == 201
    payload = response.json()
    assert payload["mode"] == "demo"
    assert payload["include_gradcam"] is True
    assert payload["gradcam"] is None
    assert payload["gradcam_notice"]
    assert "never fabricated" in payload["gradcam_notice"]
    assert "overlay_png_base64" not in payload

    stored = client.get(f"/api/v1/predictions/{payload['id']}")
    assert stored.status_code == 200
    detail = stored.json()
    assert detail["gradcam"] is None
    assert "not persisted" in (detail["gradcam_notice"] or "")
