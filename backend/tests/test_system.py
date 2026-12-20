"""System stats tests using stored prediction measurements."""

from app.db.seed import DEMO_MODEL_ID
from fastapi.testclient import TestClient

from tests.conftest import make_image_bytes


def test_mlflow_status_degrades_when_unconfigured(client: TestClient) -> None:
    response = client.get("/api/v1/system/mlflow")
    assert response.status_code == 200
    payload = response.json()
    assert payload["configured"] is False
    assert payload["reachable"] is False
    assert "not configured" in payload["message"]
    assert payload["tracking_uri"] is None


def test_system_stats_empty_latency(client: TestClient) -> None:
    response = client.get("/api/v1/system/stats")
    assert response.status_code == 200
    payload = response.json()
    assert payload["prediction_count"] == 0
    assert payload["latency_ms"] is None
    assert payload["model_count"] >= 1
    assert "No stored predictions" in payload["message"]
    assert payload["posture"]["metrics_enabled"] is True
    assert payload["posture"]["rate_limit_enabled"] is False
    assert payload["posture"]["api_key_guard_enabled"] is False


def test_system_stats_uses_measured_latency(client: TestClient) -> None:
    created = client.post(
        "/api/v1/predict",
        files={"file": ("scan.jpg", make_image_bytes(), "image/jpeg")},
        data={"model_id": str(DEMO_MODEL_ID), "threshold": "0.0"},
    )
    assert created.status_code == 201
    measured = created.json()["latency_ms"]

    response = client.get("/api/v1/system/stats")
    assert response.status_code == 200
    payload = response.json()
    assert payload["prediction_count"] == 1
    assert payload["latency_ms"]["count"] == 1
    assert payload["latency_ms"]["min_ms"] == measured
    assert payload["latency_ms"]["max_ms"] == measured
    assert payload["review_status_counts"]["above_threshold"] == 1
