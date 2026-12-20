"""TensorFlow adapter inference, Grad-CAM, and demo fallback."""

from __future__ import annotations

from pathlib import Path

import pytest
from app.core.config import Settings
from app.ml.demo_adapter import DEMO_GRADCAM_NOTICE, DemoModelAdapter
from app.ml.model_loader import ModelRegistryLoader
from app.ml.tensorflow_adapter import TensorFlowVGG16Adapter, tensorflow_available

from tests.conftest import make_image_bytes


def test_loader_falls_back_when_checkpoint_is_missing(tmp_path: Path) -> None:
    settings = Settings(
        model_artifact_path=str(tmp_path / "missing.keras"),
        nephroai_model_path="",
    )
    adapter = ModelRegistryLoader(settings).load()
    assert isinstance(adapter, DemoModelAdapter)
    assert adapter.mode == "demo"


def test_loader_falls_back_when_tensorflow_is_unavailable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    checkpoint = tmp_path / "model.keras"
    checkpoint.write_bytes(b"placeholder")
    settings = Settings(nephroai_model_path=str(checkpoint))
    monkeypatch.setattr(
        "app.ml.tensorflow_adapter.tensorflow_available",
        lambda: False,
    )
    adapter = ModelRegistryLoader(settings).load()
    assert adapter.mode == "demo"


def test_demo_adapter_never_fabricates_gradcam() -> None:
    adapter = DemoModelAdapter()
    result = adapter.predict(make_image_bytes(), include_gradcam=True)
    assert result.gradcam is None
    assert result.gradcam_notice == DEMO_GRADCAM_NOTICE
    assert "never fabricated" in (result.gradcam_notice or "")


@pytest.mark.skipif(not tensorflow_available(), reason="TensorFlow is not installed")
def test_tensorflow_adapter_predicts_and_computes_gradcam(tmp_path: Path) -> None:
    from ml.testing import save_tiny_checkpoint

    checkpoint = save_tiny_checkpoint(tmp_path / "tiny.keras")
    adapter = TensorFlowVGG16Adapter(checkpoint_path=checkpoint)
    image_bytes = make_image_bytes(size=(64, 64), color=(12, 80, 140))
    plain = adapter.predict(image_bytes, include_gradcam=False)
    explained = adapter.predict(image_bytes, include_gradcam=True)

    assert adapter.mode == "model"
    assert adapter.research_only is True
    assert plain.predicted_label in {"Normal", "Tumor"}
    assert abs(sum(plain.probabilities.values()) - 1.0) < 1e-5
    assert plain.gradcam is None
    assert explained.gradcam is not None
    assert explained.gradcam.overlay_png_base64
    assert explained.gradcam.target_layer
    assert explained.mode == "model"


@pytest.mark.skipif(not tensorflow_available(), reason="TensorFlow is not installed")
def test_loader_selects_tensorflow_adapter_for_verified_checkpoint(tmp_path: Path) -> None:
    from ml.testing import save_tiny_checkpoint

    checkpoint = save_tiny_checkpoint(tmp_path / "tiny.keras")
    settings = Settings(nephroai_model_path=str(checkpoint))
    adapter = ModelRegistryLoader(settings).load()
    assert adapter.mode == "model"
    assert adapter.name == "TensorFlowVGG16Adapter"
