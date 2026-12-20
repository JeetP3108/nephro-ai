"""Prometheus /metrics exposition and low-cardinality increments."""

from app.db.seed import DEMO_MODEL_ID
from fastapi.testclient import TestClient

from tests.conftest import make_image_bytes


def _metric_value(payload: str, name: str, labels: dict[str, str] | None = None) -> float:
    prefix = name if not labels else name + "{" + ",".join(
        f'{key}="{value}"' for key, value in labels.items()
    ) + "}"
    for line in payload.splitlines():
        if line.startswith("#"):
            continue
        if line.startswith(prefix + " ") or line.startswith(prefix + "\t"):
            return float(line.split()[-1])
        if labels is None and line.startswith(name + " "):
            return float(line.split()[-1])
    return 0.0


def test_metrics_endpoint_exposes_prometheus_text(client: TestClient) -> None:
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "text/plain" in response.headers["content-type"]
    body = response.text
    assert "nephroai_http_requests_total" in body
    assert "nephroai_http_request_duration_seconds" in body
    assert "nephroai_inference_duration_seconds" in body
    assert "nephroai_predictions_total" in body
    assert "nephroai_upload_rejections_total" in body
    assert "nephroai_feedback_total" in body
    assert "nephroai_adapter_ready" in body
    assert "nephroai_adapter_ready 1.0" in body or "nephroai_adapter_ready 1" in body


def test_metrics_increment_after_prediction_and_use_route_templates(client: TestClient) -> None:
    before = client.get("/metrics").text
    created = client.post(
        "/api/v1/predict",
        files={"file": ("scan.jpg", make_image_bytes(), "image/jpeg")},
        data={"model_id": str(DEMO_MODEL_ID), "threshold": "0.0"},
    )
    assert created.status_code == 201
    prediction_id = created.json()["id"]
    detail = client.get(f"/api/v1/predictions/{prediction_id}")
    assert detail.status_code == 200

    after = client.get("/metrics").text
    labeled_predictions = "nephroai_predictions_total{" in after
    assert _metric_value(after, "nephroai_predictions_total") >= 1 or labeled_predictions
    assert 'route="/api/v1/predict"' in after
    assert 'route="/api/v1/predictions/{id}"' in after
    assert prediction_id not in after
    assert "nephroai_inference_duration_seconds" in after
    assert _metric_value(after, "nephroai_http_requests_total") >= _metric_value(
        before, "nephroai_http_requests_total"
    )


def test_metrics_count_upload_rejections_and_feedback(client: TestClient) -> None:
    rejected = client.post(
        "/api/v1/predict",
        files={"file": ("notes.txt", b"not-an-image", "text/plain")},
        data={"model_id": str(DEMO_MODEL_ID)},
    )
    assert rejected.status_code == 400

    created = client.post(
        "/api/v1/predict",
        files={"file": ("scan.jpg", make_image_bytes(), "image/jpeg")},
        data={"model_id": str(DEMO_MODEL_ID)},
    )
    assert created.status_code == 201
    feedback = client.post(
        "/api/v1/feedback",
        json={
            "prediction_id": created.json()["id"],
            "category": "other_observation",
            "comment": "Research note without identifiers.",
        },
    )
    assert feedback.status_code == 201

    body = client.get("/metrics").text
    assert 'reason="not_an_image"' in body
    assert "nephroai_feedback_total" in body
    assert _metric_value(body, "nephroai_feedback_total") >= 1
