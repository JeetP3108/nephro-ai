"""Table and chart transforms for the playground."""

from datetime import UTC, datetime
from uuid import UUID

from nephroai_streamlit.schemas import PredictionListItem, PredictionResponse
from nephroai_streamlit.transforms import (
    history_rows,
    is_demo_mode,
    probability_chart_rows,
    session_comparison_rows,
)
from nephroai_streamlit.validation import validate_image_bytes

NOW = datetime(2026, 1, 1, tzinfo=UTC)
MODEL_ID = UUID("00000000-0000-4000-8000-000000000001")
PREDICTION_ID = UUID("11111111-1111-4111-8111-111111111111")


def _prediction() -> PredictionResponse:
    return PredictionResponse(
        id=PREDICTION_ID,
        model_id=MODEL_ID,
        image_sha256="abcdef1234567890",
        image_format="PNG",
        image_width=224,
        image_height=224,
        image_size_bytes=1000,
        predicted_label="Tumor",
        probabilities={"Normal": 0.4, "Tumor": 0.6},
        confidence=0.6,
        threshold=0.5,
        review_status="above_threshold",
        mode="demo",
        research_only=True,
        disclaimer="Demo output.",
        latency_ms=9.25,
        request_id="req-1",
        created_at=NOW,
    )


def test_probability_chart_rows() -> None:
    rows = probability_chart_rows({"Normal": 0.4, "Tumor": 0.6})
    assert rows[1]["label"] == "Tumor"
    assert rows[1]["probability"] == 0.6


def test_session_and_history_rows() -> None:
    prediction = _prediction()
    session_rows = session_comparison_rows([prediction])
    assert session_rows[0]["Mode"] == "demo"
    assert session_rows[0]["Review"] == "Above threshold"
    item = PredictionListItem(
        id=prediction.id,
        model_id=prediction.model_id,
        image_sha256=prediction.image_sha256,
        image_format=prediction.image_format,
        predicted_label=prediction.predicted_label,
        confidence=prediction.confidence,
        threshold=prediction.threshold,
        review_status=prediction.review_status,
        mode=prediction.mode,
        research_only=prediction.research_only,
        latency_ms=prediction.latency_ms,
        created_at=prediction.created_at,
    )
    history = history_rows([item])
    assert history[0]["Label"] == "Tumor"


def test_demo_mode_detection() -> None:
    assert is_demo_mode(adapter_mode="demo") is True
    assert is_demo_mode(adapter_mode="production", prediction_mode="demo") is True
    assert is_demo_mode(adapter_mode="trained") is False


def test_rejects_non_image_bytes() -> None:
    check = validate_image_bytes(b"not-an-image", declared_type="image/png")
    assert check.ok is False
