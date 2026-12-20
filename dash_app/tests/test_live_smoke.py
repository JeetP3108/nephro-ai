"""Live FastAPI smoke test for the Dash HTTP client."""

import io

from nephroai_dash.api_client import NephroAIClient
from nephroai_dash.callbacks import render_snapshot
from nephroai_dash.data import load_snapshot
from PIL import Image


def _png_bytes() -> bytes:
    image = Image.new("RGB", (64, 64), color=(66, 108, 148))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_live_fastapi_dashboard_snapshot(live_api_url: str) -> None:
    with NephroAIClient(live_api_url) as client:
        models = client.list_models()
        prediction = client.predict(
            _png_bytes(),
            filename="synthetic-dash.png",
            content_type="image/png",
            model_id=str(models[0].id),
            threshold=0.4,
        )
        assert prediction.mode == "demo"
        snapshot = load_snapshot(client)
        assert snapshot.error is None
        assert snapshot.ready is not None
        assert snapshot.ready.adapter_mode == "demo"
        assert snapshot.stats is not None
        assert snapshot.stats.prediction_count >= 1
        assert snapshot.evaluation is not None
        assert snapshot.evaluation.has_metrics is False
        rendered = render_snapshot(snapshot)
        assert "never fabricated" in str(rendered[11])
        confidence_figure = rendered[4]
        assert confidence_figure.data
