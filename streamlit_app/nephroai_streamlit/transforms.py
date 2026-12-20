"""Pure transforms for Streamlit tables and charts."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from nephroai_streamlit.schemas import PredictionListItem, PredictionResponse

REVIEW_STATUS_LABELS = {
    "above_threshold": "Above threshold",
    "requires_research_review": "Requires research review",
}


def format_percent(value: float, digits: int = 1) -> str:
    return f"{value * 100:.{digits}f}%"


def format_latency(latency_ms: float) -> str:
    return f"{latency_ms:.1f} ms"


def format_datetime(value: datetime | str) -> str:
    if isinstance(value, str):
        return value.replace("T", " ").replace("+00:00", " UTC")
    return value.strftime("%Y-%m-%d %H:%M:%S UTC")


def review_status_label(status: str) -> str:
    return REVIEW_STATUS_LABELS.get(status, status)


def probability_chart_rows(probabilities: dict[str, float]) -> list[dict[str, Any]]:
    return [
        {"label": label, "probability": probability}
        for label, probability in probabilities.items()
    ]


def session_comparison_rows(predictions: list[PredictionResponse]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for index, prediction in enumerate(predictions, start=1):
        rows.append(
            {
                "#": index,
                "Prediction ID": str(prediction.id),
                "Label": prediction.predicted_label,
                "Confidence": format_percent(prediction.confidence, 2),
                "Threshold": f"{prediction.threshold:.2f}",
                "Review": review_status_label(prediction.review_status),
                "Latency": format_latency(prediction.latency_ms),
                "Mode": prediction.mode,
                "SHA-256": prediction.image_sha256[:12],
            }
        )
    return rows


def history_rows(items: list[PredictionListItem]) -> list[dict[str, Any]]:
    return [
        {
            "Created": format_datetime(item.created_at),
            "Label": item.predicted_label,
            "Confidence": format_percent(item.confidence, 2),
            "Threshold": f"{item.threshold:.2f}",
            "Review": review_status_label(item.review_status),
            "Latency": format_latency(item.latency_ms),
            "Mode": item.mode,
            "Format": item.image_format,
            "Prediction ID": str(item.id),
        }
        for item in items
    ]


def is_demo_mode(*, adapter_mode: str | None, prediction_mode: str | None = None) -> bool:
    return adapter_mode == "demo" or prediction_mode == "demo"
