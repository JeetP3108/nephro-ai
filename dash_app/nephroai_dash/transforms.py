"""Pure transforms for Dash tables, KPIs, and empty states."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from typing import Any

from nephroai_dash.config import EMPTY_EVALUATION_TITLE
from nephroai_dash.schemas import (
    FEEDBACK_CATEGORY_LABELS,
    EvaluationListResponse,
    FeedbackResponse,
    ModelVersionResponse,
    PredictionListItem,
    SystemStatsResponse,
)

REVIEW_STATUS_LABELS = {
    "above_threshold": "Above threshold",
    "requires_research_review": "Requires research review",
}

AGREEMENT_CATEGORIES = {"output_reasonable"}
DISAGREEMENT_CATEGORIES = {
    "requires_investigation",
    "unexpected_behavior",
    "potential_limitation",
}


def format_percent(value: float, digits: int = 1) -> str:
    return f"{value * 100:.{digits}f}%"


def format_latency(latency_ms: float | None) -> str:
    if latency_ms is None:
        return "—"
    return f"{latency_ms:.1f} ms"


def format_datetime(value: datetime | str) -> str:
    if isinstance(value, str):
        return value.replace("T", " ").replace("+00:00", " UTC")
    return value.strftime("%Y-%m-%d %H:%M:%S UTC")


def review_status_label(status: str) -> str:
    return REVIEW_STATUS_LABELS.get(status, status)


def kpi_cards(
    stats: SystemStatsResponse | None,
    *,
    ready_status: str | None,
    adapter_mode: str | None,
) -> list[dict[str, str]]:
    latency = stats.latency_ms.mean_ms if stats and stats.latency_ms else None
    return [
        {"label": "API readiness", "value": ready_status or "unreachable"},
        {"label": "Adapter mode", "value": adapter_mode or "unknown"},
        {"label": "Predictions", "value": str(stats.prediction_count if stats else 0)},
        {"label": "Feedback notes", "value": str(stats.feedback_count if stats else 0)},
        {"label": "Evaluation runs", "value": str(stats.evaluation_run_count if stats else 0)},
        {"label": "Mean latency", "value": format_latency(latency)},
    ]


def prediction_table_rows(items: list[PredictionListItem]) -> list[dict[str, Any]]:
    return [
        {
            "created_at": format_datetime(item.created_at),
            "predicted_label": item.predicted_label,
            "confidence": format_percent(item.confidence, 2),
            "threshold": f"{item.threshold:.2f}",
            "review_status": review_status_label(item.review_status),
            "latency_ms": f"{item.latency_ms:.1f}",
            "mode": item.mode,
            "image_format": item.image_format,
            "id": str(item.id),
        }
        for item in items
    ]


def confidence_values(items: list[PredictionListItem]) -> list[float]:
    return [item.confidence for item in items]


def latency_values(items: list[PredictionListItem]) -> list[float]:
    return [item.latency_ms for item in items]


def review_flag_counts(stats: SystemStatsResponse | None) -> dict[str, int]:
    if stats is None:
        return {}
    return {
        review_status_label(status): count
        for status, count in stats.review_status_counts.items()
    }


def evaluation_empty_state(evaluation: EvaluationListResponse | None) -> dict[str, str] | None:
    if evaluation is None:
        return {
            "title": EMPTY_EVALUATION_TITLE,
            "message": "Evaluation records could not be loaded.",
        }
    if evaluation.runs and evaluation.has_metrics:
        return None
    return {
        "title": EMPTY_EVALUATION_TITLE,
        "message": evaluation.message,
    }


def numeric_metric_rows(
    evaluation: EvaluationListResponse,
    models: list[ModelVersionResponse],
) -> list[dict[str, Any]]:
    model_names = {str(model.id): f"{model.name} {model.version}" for model in models}
    rows: list[dict[str, Any]] = []
    for run in evaluation.runs:
        if not run.metrics:
            continue
        for key, value in run.metrics.items():
            if isinstance(value, bool) or not isinstance(value, int | float):
                continue
            rows.append(
                {
                    "run": f"{run.dataset_name} · {run.split}",
                    "model": model_names.get(str(run.model_id), str(run.model_id)),
                    "metric": key,
                    "value": float(value),
                }
            )
    return rows


def feedback_breakdown(items: list[FeedbackResponse]) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for item in items:
        if item.category in AGREEMENT_CATEGORIES:
            counts["Agreement"] += 1
        elif item.category in DISAGREEMENT_CATEGORIES:
            counts["Disagreement / investigation"] += 1
        else:
            counts["Other observation"] += 1
    return dict(counts)


def feedback_category_counts(items: list[FeedbackResponse]) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for item in items:
        counts[FEEDBACK_CATEGORY_LABELS.get(item.category, item.category)] += 1
    return dict(counts)


def feedback_table_rows(items: list[FeedbackResponse]) -> list[dict[str, Any]]:
    return [
        {
            "created_at": format_datetime(item.created_at),
            "category": FEEDBACK_CATEGORY_LABELS.get(item.category, item.category),
            "comment": item.comment,
            "prediction_id": str(item.prediction_id),
        }
        for item in items
    ]


def model_table_rows(models: list[ModelVersionResponse]) -> list[dict[str, Any]]:
    return [
        {
            "name": model.name,
            "version": model.version,
            "mode": model.mode,
            "adapter_type": model.adapter_type,
            "research_only": str(model.research_only),
            "active": str(model.is_active),
            "classes": ", ".join(model.classes),
        }
        for model in models
    ]
