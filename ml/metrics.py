"""Held-out classification metrics computed from real labels and scores.

Empty or single-class edge cases return ``None`` for ranking metrics instead of
inventing values.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from ml.preprocessing import CLASS_NAMES


def confusion_matrix_counts(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    *,
    labels: tuple[str, ...] = CLASS_NAMES,
) -> list[list[int]]:
    """Return a square confusion matrix with rows=actual and columns=predicted."""

    index = {label: position for position, label in enumerate(labels)}
    matrix = np.zeros((len(labels), len(labels)), dtype=int)
    truth_values = np.asarray(y_true).tolist()
    predicted_values = np.asarray(y_pred).tolist()
    for truth, predicted in zip(truth_values, predicted_values, strict=True):
        matrix[index[str(truth)], index[str(predicted)]] += 1
    return matrix.tolist()


def classification_metrics(
    y_true: list[str] | np.ndarray,
    y_pred: list[str] | np.ndarray,
    y_score: list[float] | np.ndarray,
    *,
    labels: tuple[str, ...] = CLASS_NAMES,
    positive_label: str = "Tumor",
) -> dict[str, Any]:
    """Compute accuracy, precision, recall, F1, ROC-AUC, PR-AUC, and support."""

    truth = np.asarray(y_true)
    predicted = np.asarray(y_pred)
    scores = np.asarray(y_score, dtype=np.float64)
    if truth.size == 0:
        raise ValueError("Cannot compute evaluation metrics on an empty labeled set.")
    if truth.shape != predicted.shape or truth.shape[0] != scores.shape[0]:
        raise ValueError("Label, prediction, and score arrays must have the same length.")

    matrix = confusion_matrix_counts(truth, predicted, labels=labels)
    tn, fp, fn, tp = _binary_counts(matrix, labels, positive_label)
    support = int(truth.size)
    accuracy = float((tp + tn) / support)
    precision = _safe_div(tp, tp + fp)
    recall = _safe_div(tp, tp + fn)
    f1 = _f1(precision, recall)
    binary_true = (truth == positive_label).astype(int)
    roc_auc = _roc_auc(binary_true, scores)
    pr_auc = _pr_auc(binary_true, scores)
    return {
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "roc_auc": roc_auc,
        "pr_auc": pr_auc,
        "support": support,
        "positive_label": positive_label,
        "true_negative": tn,
        "false_positive": fp,
        "false_negative": fn,
        "true_positive": tp,
        "confusion_matrix": matrix,
        "labels": list(labels),
    }


def _binary_counts(
    matrix: list[list[int]],
    labels: tuple[str, ...],
    positive_label: str,
) -> tuple[int, int, int, int]:
    if list(labels) != ["Normal", "Tumor"] or positive_label != "Tumor":
        # Generic binary fallback using the provided positive label.
        positive_index = list(labels).index(positive_label)
        negative_index = 1 - positive_index if len(labels) == 2 else 0
        tn = matrix[negative_index][negative_index]
        fp = matrix[negative_index][positive_index]
        fn = matrix[positive_index][negative_index]
        tp = matrix[positive_index][positive_index]
        return tn, fp, fn, tp
    tn = matrix[0][0]
    fp = matrix[0][1]
    fn = matrix[1][0]
    tp = matrix[1][1]
    return tn, fp, fn, tp


def _safe_div(numerator: int, denominator: int) -> float | None:
    if denominator == 0:
        return None
    return float(numerator / denominator)


def _f1(precision: float | None, recall: float | None) -> float | None:
    if precision is None or recall is None:
        return None
    if precision + recall == 0:
        return 0.0
    return float(2 * precision * recall / (precision + recall))


def _roc_auc(y_true: np.ndarray, y_score: np.ndarray) -> float | None:
    if len(np.unique(y_true)) < 2:
        return None
    try:
        from sklearn.metrics import roc_auc_score
    except ImportError:
        return _roc_auc_numpy(y_true, y_score)
    return float(roc_auc_score(y_true, y_score))


def _pr_auc(y_true: np.ndarray, y_score: np.ndarray) -> float | None:
    if len(np.unique(y_true)) < 2:
        return None
    try:
        from sklearn.metrics import average_precision_score
    except ImportError:
        return None
    return float(average_precision_score(y_true, y_score))


def _roc_auc_numpy(y_true: np.ndarray, y_score: np.ndarray) -> float | None:
    positives = y_score[y_true == 1]
    negatives = y_score[y_true == 0]
    if positives.size == 0 or negatives.size == 0:
        return None
    # Mann-Whitney U statistic.
    total = 0.0
    for positive in positives:
        total += float(np.sum(positive > negatives) + 0.5 * np.sum(positive == negatives))
    return float(total / (positives.size * negatives.size))
