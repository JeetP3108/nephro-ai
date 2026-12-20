"""Demo adapter unit tests."""

from app.ml.demo_adapter import DemoModelAdapter

from tests.conftest import make_image_bytes


def test_demo_adapter_is_deterministic_and_labeled() -> None:
    adapter = DemoModelAdapter()
    image_bytes = make_image_bytes()
    first = adapter.predict(image_bytes)
    second = adapter.predict(image_bytes)
    assert first == second
    assert first.mode == "demo"
    assert first.research_only is True
    assert first.predicted_label in {"Normal", "Tumor"}
    assert abs(sum(first.probabilities.values()) - 1.0) < 1e-6
    assert "not clinical accuracy" in first.disclaimer
    assert adapter.is_ready() is True
    assert first.gradcam is None


def test_demo_adapter_changes_with_image_digest() -> None:
    adapter = DemoModelAdapter()
    first = adapter.predict(make_image_bytes(color=(1, 2, 3)))
    second = adapter.predict(make_image_bytes(color=(250, 240, 230)))
    assert first.probabilities != second.probabilities
