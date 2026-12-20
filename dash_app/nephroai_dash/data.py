"""Load dashboard snapshots from FastAPI. No local metric invention."""

from __future__ import annotations

from dataclasses import dataclass, field

from nephroai_dash.api_client import NephroAIClient
from nephroai_dash.errors import ApiError
from nephroai_dash.schemas import (
    ConfusionMatrixResponse,
    EvaluationListResponse,
    FeedbackResponse,
    ModelVersionResponse,
    PredictionListItem,
    ReadyResponse,
    SystemStatsResponse,
)


@dataclass
class DashboardSnapshot:
    ready: ReadyResponse | None = None
    stats: SystemStatsResponse | None = None
    models: list[ModelVersionResponse] = field(default_factory=list)
    predictions: list[PredictionListItem] = field(default_factory=list)
    prediction_total: int = 0
    evaluation: EvaluationListResponse | None = None
    confusion: ConfusionMatrixResponse | None = None
    feedback: list[FeedbackResponse] = field(default_factory=list)
    error: str | None = None


def load_snapshot(
    client: NephroAIClient,
    *,
    review_status: str | None = None,
    model_id: str | None = None,
) -> DashboardSnapshot:
    snapshot = DashboardSnapshot()
    try:
        snapshot.ready = client.ready()
        snapshot.stats = client.system_stats()
        snapshot.models = client.list_models()
        page = client.list_predictions(
            page=1,
            page_size=100,
            review_status=review_status or None,
            model_id=model_id or None,
        )
        snapshot.predictions = page.items
        snapshot.prediction_total = page.total
        snapshot.evaluation = client.list_evaluation_runs()
        snapshot.confusion = client.get_confusion_matrix()
        feedback_page = client.list_feedback(page=1, page_size=100)
        snapshot.feedback = feedback_page.items
    except ApiError as exc:
        snapshot.error = exc.message
    return snapshot
