"""Held-out evaluation runner computes metrics from a real checkpoint."""

from __future__ import annotations

from pathlib import Path

import pytest

from ml.evaluate import evaluate_checkpoint
from ml.tests.conftest import write_image

pytest.importorskip("tensorflow")


def test_evaluate_checkpoint_computes_real_metrics(tmp_path: Path) -> None:
    from ml.testing import save_tiny_checkpoint

    checkpoint = save_tiny_checkpoint(tmp_path / "tiny.keras")
    dataset = tmp_path / "holdout"
    write_image(dataset / "Normal" / "n1.png", color=(12, 24, 36))
    write_image(dataset / "Normal" / "n2.png", color=(20, 30, 40))
    write_image(dataset / "Tumor" / "t1.png", color=(200, 30, 30))
    write_image(dataset / "Tumor" / "t2.png", color=(180, 40, 40))

    result = evaluate_checkpoint(
        checkpoint_path=checkpoint,
        dataset_dir=dataset,
        dataset_name="fixture-holdout",
        split="held-out",
    )
    assert result.sample_count == 4
    assert result.labels == ["Normal", "Tumor"]
    assert len(result.confusion_matrix) == 2
    assert sum(sum(row) for row in result.confusion_matrix) == 4
    assert result.metrics["support"] == 4
    assert 0.0 <= float(result.metrics["accuracy"]) <= 1.0
    assert result.dataset_sha256
    assert result.provenance["preprocessing"]["rescale"] == "1/255.0"
    assert "clinical validation" in result.notes
    payload = result.api_payload()
    assert "confusion_matrix" not in payload["metrics"]
