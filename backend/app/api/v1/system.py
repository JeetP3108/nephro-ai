"""System statistics from stored predictions only."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.showcase import visible_to_visit
from app.core.visitor_session import current_session_id
from app.db.models import EvaluationRun, ModelVersion, Prediction, ResearcherFeedback
from app.db.session import get_db
from app.ml.repo_path import ensure_repo_root_on_path
from app.schemas.system import (
    LatencyStats,
    MLflowStatusResponse,
    SecurityPosture,
    SystemStatsResponse,
)

ensure_repo_root_on_path()

router = APIRouter(prefix="/system", tags=["system"])


def _percentile(sorted_values: list[float], percentile: float) -> float:
    if not sorted_values:
        raise ValueError("percentile requires at least one value")
    if len(sorted_values) == 1:
        return sorted_values[0]
    rank = (len(sorted_values) - 1) * percentile
    lower = int(rank)
    upper = min(lower + 1, len(sorted_values) - 1)
    weight = rank - lower
    return sorted_values[lower] * (1.0 - weight) + sorted_values[upper] * weight


@router.get("/stats", response_model=SystemStatsResponse)
def system_stats(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> SystemStatsResponse:
    session_id = current_session_id(request)
    prediction_visibility = visible_to_visit(Prediction.session_id, session_id)
    feedback_visibility = visible_to_visit(ResearcherFeedback.session_id, session_id)
    prediction_filters = [prediction_visibility] if prediction_visibility is not None else []
    feedback_filters = [feedback_visibility] if feedback_visibility is not None else []
    evaluation_filters = (
        [EvaluationRun.session_id == session_id] if session_id is not None else []
    )

    prediction_count_stmt = select(func.count()).select_from(Prediction)
    feedback_count_stmt = select(func.count()).select_from(ResearcherFeedback)
    evaluation_count_stmt = select(func.count()).select_from(EvaluationRun)
    if prediction_filters:
        prediction_count_stmt = prediction_count_stmt.where(*prediction_filters)
    if feedback_filters:
        feedback_count_stmt = feedback_count_stmt.where(*feedback_filters)
    if evaluation_filters:
        evaluation_count_stmt = evaluation_count_stmt.where(*evaluation_filters)

    prediction_count = int(db.scalar(prediction_count_stmt) or 0)
    feedback_count = int(db.scalar(feedback_count_stmt) or 0)
    evaluation_run_count = int(db.scalar(evaluation_count_stmt) or 0)
    model_count = int(db.scalar(select(func.count()).select_from(ModelVersion)) or 0)

    status_stmt = select(Prediction.review_status, func.count()).group_by(Prediction.review_status)
    if prediction_filters:
        status_stmt = status_stmt.where(*prediction_filters)
    status_rows = db.execute(status_stmt).all()
    review_status_counts = {status: int(count) for status, count in status_rows}

    latency_stats: LatencyStats | None = None
    if prediction_count:
        latency_stmt = select(Prediction.latency_ms)
        if prediction_filters:
            latency_stmt = latency_stmt.where(*prediction_filters)
        latencies = sorted(float(value) for value in db.scalars(latency_stmt).all())
        latency_stats = LatencyStats(
            count=len(latencies),
            min_ms=min(latencies),
            max_ms=max(latencies),
            mean_ms=round(sum(latencies) / len(latencies), 3),
            p50_ms=round(_percentile(latencies, 0.50), 3),
            p95_ms=round(_percentile(latencies, 0.95), 3),
        )

    message = (
        "Latency statistics are computed from stored prediction measurements."
        if latency_stats
        else "No stored predictions are available for latency statistics."
    )
    return SystemStatsResponse(
        prediction_count=prediction_count,
        feedback_count=feedback_count,
        evaluation_run_count=evaluation_run_count,
        model_count=model_count,
        review_status_counts=review_status_counts,
        latency_ms=latency_stats,
        message=message,
        posture=SecurityPosture(
            metrics_enabled=settings.metrics_enabled,
            rate_limit_enabled=settings.rate_limit_enabled,
            api_key_guard_enabled=settings.api_key_guard_enabled,
        ),
    )


@router.get("/mlflow", response_model=MLflowStatusResponse)
def mlflow_status(settings: Settings = Depends(get_settings)) -> MLflowStatusResponse:
    """Read-only MLflow tracking metadata. Degrades when MLflow is unconfigured."""

    import os

    from ml.mlflow_tracking import get_mlflow_status

    if settings.mlflow_tracking_uri and not os.environ.get("MLFLOW_TRACKING_URI"):
        os.environ["MLFLOW_TRACKING_URI"] = settings.mlflow_tracking_uri
    if settings.mlflow_experiment_name:
        os.environ.setdefault("MLFLOW_EXPERIMENT_NAME", settings.mlflow_experiment_name)
    if settings.mlflow_registered_model_name:
        os.environ.setdefault(
            "MLFLOW_REGISTERED_MODEL_NAME", settings.mlflow_registered_model_name
        )
    status = get_mlflow_status()
    return MLflowStatusResponse.model_validate(status.as_dict())
