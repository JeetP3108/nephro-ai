"""API client unit tests using httpx MockTransport."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

import httpx
import pytest
from nephroai_streamlit.api_client import NephroAIClient
from nephroai_streamlit.errors import ApiError
from nephroai_streamlit.schemas import FeedbackCreate

MODEL_ID = "00000000-0000-4000-8000-000000000001"
PREDICTION_ID = "11111111-1111-4111-8111-111111111111"
NOW = datetime(2026, 1, 1, tzinfo=UTC).isoformat()


def _model_payload() -> dict[str, object]:
    return {
        "id": MODEL_ID,
        "name": "DemoModelAdapter",
        "version": "0.1.0",
        "adapter_type": "demo",
        "mode": "demo",
        "research_only": True,
        "description": "Labeled demo adapter.",
        "input_width": 224,
        "input_height": 224,
        "input_channels": 3,
        "classes": ["Normal", "Tumor"],
        "is_active": True,
        "created_at": NOW,
        "updated_at": NOW,
    }


def _prediction_payload() -> dict[str, object]:
    return {
        "id": PREDICTION_ID,
        "model_id": MODEL_ID,
        "image_sha256": "abc123",
        "image_format": "PNG",
        "image_width": 224,
        "image_height": 224,
        "image_size_bytes": 1200,
        "predicted_label": "Normal",
        "probabilities": {"Normal": 0.62, "Tumor": 0.38},
        "confidence": 0.62,
        "threshold": 0.5,
        "review_status": "above_threshold",
        "mode": "demo",
        "research_only": True,
        "disclaimer": "Demo output. Not clinical accuracy.",
        "latency_ms": 12.5,
        "request_id": "req-1",
        "created_at": NOW,
        "include_gradcam": False,
        "gradcam": None,
        "gradcam_notice": None,
    }


def _handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path == "/health":
        return httpx.Response(200, json={"status": "ok", "service": "NephroAI"})
    if path == "/ready":
        return httpx.Response(
            200,
            json={
                "status": "ready",
                "database": True,
                "model_adapter": True,
                "adapter_mode": "demo",
                "research_only": True,
            },
        )
    if path == "/api/v1/models":
        return httpx.Response(200, json=[_model_payload()])
    if path == "/api/v1/predict":
        return httpx.Response(201, json=_prediction_payload())
    if path == "/api/v1/predictions":
        item = {
            key: _prediction_payload()[key]
            for key in (
                "id",
                "model_id",
                "image_sha256",
                "image_format",
                "predicted_label",
                "confidence",
                "threshold",
                "review_status",
                "mode",
                "research_only",
                "latency_ms",
                "created_at",
            )
        }
        return httpx.Response(200, json={"items": [item], "page": 1, "page_size": 20, "total": 1})
    if path == "/api/v1/evaluation":
        return httpx.Response(
            200,
            json={
                "runs": [],
                "has_metrics": False,
                "message": "No evaluation runs are stored. Metrics are not fabricated.",
            },
        )
    if path == "/api/v1/feedback" and request.method == "GET":
        return httpx.Response(200, json={"items": [], "page": 1, "page_size": 20, "total": 0})
    if path == "/api/v1/feedback" and request.method == "POST":
        return httpx.Response(
            201,
            json={
                "id": "22222222-2222-4222-8222-222222222222",
                "prediction_id": PREDICTION_ID,
                "category": "output_reasonable",
                "comment": "Looks consistent with the demo adapter.",
                "created_at": NOW,
                "pii_warning": "Do not include patient names.",
            },
        )
    if path == "/api/v1/system/stats":
        return httpx.Response(
            200,
            json={
                "prediction_count": 1,
                "feedback_count": 0,
                "evaluation_run_count": 0,
                "model_count": 1,
                "review_status_counts": {"above_threshold": 1},
                "latency_ms": {
                    "count": 1,
                    "min_ms": 12.5,
                    "max_ms": 12.5,
                    "mean_ms": 12.5,
                    "p50_ms": 12.5,
                    "p95_ms": 12.5,
                },
                "message": "Latency statistics are computed from stored prediction measurements.",
            },
        )
    return httpx.Response(404, json={"detail": "Not found."})


def test_client_reads_typed_endpoints() -> None:
    transport = httpx.MockTransport(_handler)
    with NephroAIClient("http://nephroai.test", transport=transport) as client:
        assert client.health().status == "ok"
        ready = client.ready()
        assert ready.adapter_mode == "demo"
        models = client.list_models()
        assert models[0].mode == "demo"
        prediction = client.predict(
            b"png-bytes",
            filename="sample.png",
            content_type="image/png",
            model_id=MODEL_ID,
            threshold=0.5,
        )
        assert prediction.research_only is True
        history = client.list_predictions()
        assert history.total == 1
        evaluation = client.list_evaluation_runs()
        assert evaluation.has_metrics is False
        assert "not fabricated" in evaluation.message
        feedback = client.create_feedback(
            FeedbackCreate(
                prediction_id=UUID(PREDICTION_ID),
                category="output_reasonable",
                comment="Looks consistent with the demo adapter.",
            )
        )
        assert feedback.category == "output_reasonable"
        stats = client.system_stats()
        assert stats.prediction_count == 1


def test_ready_accepts_503_payload() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            503,
            json={
                "status": "not_ready",
                "database": False,
                "model_adapter": True,
                "adapter_mode": "demo",
                "research_only": True,
            },
        )

    with NephroAIClient("http://nephroai.test", transport=httpx.MockTransport(handler)) as client:
        ready = client.ready()
        assert ready.status == "not_ready"
        assert ready.database is False


def test_unreachable_api_raises_api_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    with NephroAIClient("http://nephroai.test", transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(ApiError, match="Unable to reach the NephroAI API"):
            client.health()


def test_http_error_uses_fastapi_detail() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            400,
            json={
                "detail": {
                    "message": "Uploaded file is not a recognized image.",
                    "code": "not_an_image",
                }
            },
        )

    with NephroAIClient("http://nephroai.test", transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(ApiError) as exc_info:
            client.predict(b"nope", filename="bad.txt", content_type="text/plain")
        assert exc_info.value.code == "not_an_image"
        assert "recognized image" in exc_info.value.message
