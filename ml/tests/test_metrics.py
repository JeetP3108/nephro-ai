"""Evaluation metric math uses real labels and never invents ranking scores."""

from __future__ import annotations

import pytest

from ml.metrics import classification_metrics, confusion_matrix_counts


def test_confusion_matrix_and_scalar_metrics() -> None:
    y_true = ["Normal", "Normal", "Tumor", "Tumor"]
    y_pred = ["Normal", "Tumor", "Tumor", "Tumor"]
    y_score = [0.1, 0.6, 0.8, 0.9]
    matrix = confusion_matrix_counts(y_true, y_pred)
    assert matrix == [[1, 1], [0, 2]]

    metrics = classification_metrics(y_true, y_pred, y_score)
    assert metrics["accuracy"] == pytest.approx(0.75)
    assert metrics["precision"] == pytest.approx(2 / 3)
    assert metrics["recall"] == pytest.approx(1.0)
    assert metrics["f1"] == pytest.approx(0.8)
    assert metrics["true_positive"] == 2
    assert metrics["false_positive"] == 1
    assert metrics["roc_auc"] == pytest.approx(1.0)
    assert metrics["pr_auc"] is not None
    assert metrics["support"] == 4


def test_roc_auc_is_none_for_single_class_labels() -> None:
    metrics = classification_metrics(
        ["Normal", "Normal"],
        ["Normal", "Tumor"],
        [0.2, 0.7],
    )
    assert metrics["roc_auc"] is None
    assert metrics["pr_auc"] is None
    assert metrics["accuracy"] == pytest.approx(0.5)


def test_empty_labels_are_rejected() -> None:
    with pytest.raises(ValueError, match="empty"):
        classification_metrics([], [], [])
