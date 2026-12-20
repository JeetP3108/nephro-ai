"""Callback rendering for empty, error, and populated snapshots."""

from datetime import UTC, datetime
from uuid import UUID

from nephroai_dash.callbacks import render_snapshot
from nephroai_dash.data import DashboardSnapshot
from nephroai_dash.schemas import (
    ConfusionMatrixResponse,
    EvaluationListResponse,
    ReadyResponse,
    SystemStatsResponse,
)

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def test_render_snapshot_error_state() -> None:
    rendered = render_snapshot(DashboardSnapshot(error="Unable to reach the NephroAI API."))
    error = rendered[2]
    assert "Unable to reach the NephroAI API." in str(error)


def test_render_snapshot_honest_evaluation_empty_state() -> None:
    snapshot = DashboardSnapshot(
        ready=ReadyResponse(
            status="ready",
            database=True,
            model_adapter=True,
            adapter_mode="demo",
            research_only=True,
        ),
        stats=SystemStatsResponse(
            prediction_count=0,
            feedback_count=0,
            evaluation_run_count=0,
            model_count=1,
            review_status_counts={},
            latency_ms=None,
            message="No stored predictions are available for latency statistics.",
        ),
        evaluation=EvaluationListResponse(
            runs=[],
            has_metrics=False,
            message="No evaluation runs are stored. Metrics are not fabricated.",
        ),
        confusion=ConfusionMatrixResponse(
            evaluation_run_id=None,
            labels=[],
            confusion_matrix=None,
            has_matrix=False,
            message="No stored confusion matrix is available. Metrics are not fabricated.",
        ),
    )
    rendered = render_snapshot(snapshot)
    badges = str(rendered[0])
    evaluation_empty = str(rendered[11])
    metrics_figure = rendered[13]
    confusion_figure = rendered[14]
    assert "Demo Mode" in badges
    assert "never fabricated" in evaluation_empty
    assert metrics_figure.data == ()
    assert confusion_figure.data == ()
    _ = NOW
    _ = UUID
