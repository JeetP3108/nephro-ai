"""Live FastAPI smoke test for the Streamlit HTTP client."""

from nephroai_streamlit.api_client import NephroAIClient
from nephroai_streamlit.schemas import FeedbackCreate
from nephroai_streamlit.synthetic import create_synthetic_png_bytes


def test_live_fastapi_predict_and_history(live_api_url: str) -> None:
    with NephroAIClient(live_api_url) as client:
        health = client.health()
        assert health.status == "ok"
        ready = client.ready()
        assert ready.status == "ready"
        assert ready.adapter_mode == "demo"
        assert ready.research_only is True

        models = client.list_models()
        assert models
        assert models[0].mode == "demo"

        prediction = client.predict(
            create_synthetic_png_bytes("radial-disk"),
            filename="synthetic-radial-disk.png",
            content_type="image/png",
            model_id=str(models[0].id),
            threshold=0.5,
        )
        assert prediction.mode == "demo"
        assert prediction.research_only is True
        disclaimer = prediction.disclaimer.lower()
        assert "not clinical accuracy" in disclaimer or "not a diagnosis" in disclaimer

        history = client.list_predictions(page=1, page_size=10)
        assert history.total >= 1
        assert any(item.id == prediction.id for item in history.items)

        feedback = client.create_feedback(
            FeedbackCreate(
                prediction_id=prediction.id,
                category="other_observation",
                comment="Streamlit live smoke test against FastAPI.",
            )
        )
        assert feedback.prediction_id == prediction.id

        evaluation = client.list_evaluation_runs()
        assert evaluation.has_metrics is False
        assert evaluation.runs == []
        assert "not fabricated" in evaluation.message

        stats = client.system_stats()
        assert stats.prediction_count >= 1
        assert stats.evaluation_run_count == 0
