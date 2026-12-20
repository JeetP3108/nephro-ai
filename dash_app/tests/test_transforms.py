"""Honest empty states and table transforms."""

from datetime import UTC, datetime
from uuid import UUID

from nephroai_dash.schemas import (
    EvaluationListResponse,
    FeedbackResponse,
    PredictionListItem,
    SystemStatsResponse,
)
from nephroai_dash.transforms import (
    evaluation_empty_state,
    feedback_breakdown,
    kpi_cards,
    numeric_metric_rows,
    prediction_table_rows,
)

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def test_evaluation_empty_state_never_invents_metrics() -> None:
    evaluation = EvaluationListResponse(
        runs=[],
        has_metrics=False,
        message="No evaluation runs are stored. Metrics are not fabricated.",
    )
    empty = evaluation_empty_state(evaluation)
    assert empty is not None
    assert "never fabricated" in empty["title"]
    assert numeric_metric_rows(evaluation, []) == []


def test_prediction_rows_and_kpis() -> None:
    item = PredictionListItem(
        id=UUID("11111111-1111-4111-8111-111111111111"),
        model_id=UUID("00000000-0000-4000-8000-000000000001"),
        image_sha256="abc",
        image_format="PNG",
        predicted_label="Normal",
        confidence=0.71,
        threshold=0.5,
        review_status="above_threshold",
        mode="demo",
        research_only=True,
        latency_ms=11.2,
        created_at=NOW,
    )
    rows = prediction_table_rows([item])
    assert rows[0]["mode"] == "demo"
    stats = SystemStatsResponse(
        prediction_count=1,
        feedback_count=0,
        evaluation_run_count=0,
        model_count=1,
        review_status_counts={"above_threshold": 1},
        latency_ms=None,
        message="No stored predictions are available for latency statistics.",
    )
    cards = kpi_cards(stats, ready_status="ready", adapter_mode="demo")
    assert cards[1]["value"] == "demo"
    assert cards[2]["value"] == "1"


def test_feedback_breakdown_groups_agreement() -> None:
    items = [
        FeedbackResponse(
            id=UUID("22222222-2222-4222-8222-222222222222"),
            prediction_id=UUID("11111111-1111-4111-8111-111111111111"),
            category="output_reasonable",
            comment="Consistent with the labeled demo adapter.",
            created_at=NOW,
            pii_warning="Do not include patient names.",
        ),
        FeedbackResponse(
            id=UUID("33333333-3333-4333-8333-333333333333"),
            prediction_id=UUID("11111111-1111-4111-8111-111111111111"),
            category="requires_investigation",
            comment="Needs a closer research review.",
            created_at=NOW,
            pii_warning="Do not include patient names.",
        ),
    ]
    breakdown = feedback_breakdown(items)
    assert breakdown["Agreement"] == 1
    assert breakdown["Disagreement / investigation"] == 1
