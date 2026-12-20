"""API client unit tests using httpx MockTransport."""

from __future__ import annotations

from datetime import UTC, datetime

import httpx
import pytest
from nephroai_dash.api_client import NephroAIClient
from nephroai_dash.errors import ApiError

MODEL_ID = "00000000-0000-4000-8000-000000000001"
NOW = datetime(2026, 1, 1, tzinfo=UTC).isoformat()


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
        return httpx.Response(
            200,
            json=[
                {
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
            ],
        )
    if path == "/api/v1/predictions":
        return httpx.Response(200, json={"items": [], "page": 1, "page_size": 50, "total": 0})
    if path == "/api/v1/evaluation":
        return httpx.Response(
            200,
            json={
                "runs": [],
                "has_metrics": False,
                "message": "No evaluation runs are stored. Metrics are not fabricated.",
            },
        )
    if path == "/api/v1/evaluation/confusion-matrix":
        return httpx.Response(
            200,
            json={
                "evaluation_run_id": None,
                "labels": [],
                "confusion_matrix": None,
                "has_matrix": False,
                "message": "No stored confusion matrix is available. Metrics are not fabricated.",
            },
        )
    if path == "/api/v1/feedback":
        return httpx.Response(200, json={"items": [], "page": 1, "page_size": 50, "total": 0})
    if path == "/api/v1/system/stats":
        return httpx.Response(
            200,
            json={
                "prediction_count": 0,
                "feedback_count": 0,
                "evaluation_run_count": 0,
                "model_count": 1,
                "review_status_counts": {},
                "latency_ms": None,
                "message": "No stored predictions are available for latency statistics.",
            },
        )
    return httpx.Response(404, json={"detail": "Not found."})


def test_client_reads_evaluation_empty_state() -> None:
    with NephroAIClient("http://nephroai.test", transport=httpx.MockTransport(_handler)) as client:
        evaluation = client.list_evaluation_runs()
        matrix = client.get_confusion_matrix()
        stats = client.system_stats()
        assert evaluation.has_metrics is False
        assert "not fabricated" in evaluation.message
        assert matrix.has_matrix is False
        assert matrix.confusion_matrix is None
        assert stats.latency_ms is None


def test_unreachable_api_raises_api_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    with NephroAIClient("http://nephroai.test", transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(ApiError, match="Unable to reach the NephroAI API"):
            client.system_stats()
