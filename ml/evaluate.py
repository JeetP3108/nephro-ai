"""Reproducible held-out evaluation runner.

Evaluates a verified checkpoint against a labeled ``Normal/`` + ``Tumor/``
folder, computes real metrics, optionally logs to MLflow, and can submit the
verified run to FastAPI. Metrics are never fabricated.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from ml.checkpoint import resolve_checkpoint_ref, verify_local_checkpoint
from ml.dataset import HeldOutDataset, load_held_out_folder
from ml.metrics import classification_metrics
from ml.preprocessing import CLASS_NAMES, preprocess_image_path

RESEARCH_NOTES = (
    "Held-out research evaluation. Metrics are computed from labeled images and "
    "are not clinical validation, HIPAA compliance, FDA approval, or GxP certification."
)


@dataclass(frozen=True)
class EvaluationResult:
    dataset_name: str
    split: str
    sample_count: int
    labels: list[str]
    metrics: dict[str, Any]
    confusion_matrix: list[list[int]]
    dataset_sha256: str
    provenance: dict[str, Any]
    notes: str
    checkpoint_sha256: str | None
    checkpoint_path: str | None

    def api_payload(self, model_id: str | None = None) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "dataset_name": self.dataset_name,
            "split": self.split,
            "metrics": {
                key: value
                for key, value in self.metrics.items()
                if key not in {"confusion_matrix", "labels"}
            },
            "confusion_matrix": self.confusion_matrix,
            "labels": self.labels,
            "sample_count": self.sample_count,
            "notes": self.notes,
            "dataset_sha256": self.dataset_sha256,
            "provenance": self.provenance,
        }
        if model_id:
            payload["model_id"] = model_id
        return payload


def load_keras_model(checkpoint_path: Path) -> Any:
    try:
        from tensorflow import keras
    except ImportError as exc:
        raise RuntimeError(
            "TensorFlow is required to evaluate a Keras checkpoint. "
            "Install the ml extras or tensorflow-cpu."
        ) from exc
    return keras.models.load_model(checkpoint_path)


def predict_dataset(
    model: Any, dataset: HeldOutDataset
) -> tuple[list[str], list[str], list[float]]:
    y_true: list[str] = []
    y_pred: list[str] = []
    y_score: list[float] = []
    for sample in dataset.samples:
        batch = np.expand_dims(preprocess_image_path(sample.path, batch=False), axis=0)
        probabilities = np.asarray(model.predict(batch, verbose=0)[0], dtype=np.float64)
        if probabilities.shape[0] != len(CLASS_NAMES):
            raise ValueError(
                "Checkpoint produced "
                f"{probabilities.shape[0]} outputs; expected {len(CLASS_NAMES)}."
            )
        predicted_index = int(np.argmax(probabilities))
        y_true.append(sample.label)
        y_pred.append(CLASS_NAMES[predicted_index])
        y_score.append(float(probabilities[CLASS_NAMES.index("Tumor")]))
    return y_true, y_pred, y_score


def evaluate_checkpoint(
    *,
    checkpoint_path: Path | str,
    dataset_dir: Path | str,
    dataset_name: str | None = None,
    split: str = "held-out",
    expected_sha256: str | None = None,
) -> EvaluationResult:
    path = Path(checkpoint_path).expanduser().resolve()
    checkpoint_sha256 = verify_local_checkpoint(path, expected_sha256=expected_sha256)
    dataset = load_held_out_folder(dataset_dir)
    model = load_keras_model(path)
    y_true, y_pred, y_score = predict_dataset(model, dataset)
    computed = classification_metrics(y_true, y_pred, y_score, labels=CLASS_NAMES)
    matrix = computed.pop("confusion_matrix")
    labels = computed.pop("labels")
    provenance = {
        "dataset_root_name": dataset.root.name,
        "dataset_sha256": dataset.dataset_sha256,
        "class_counts": dataset.class_counts,
        "split": split,
        "preprocessing": {
            "image_size": [224, 224, 3],
            "rescale": "1/255.0",
            "color_mode": "RGB",
        },
        "checkpoint_sha256": checkpoint_sha256,
        "checkpoint_name": path.name,
        "evaluated_at": datetime.now(UTC).isoformat(),
        "research_only": True,
    }
    return EvaluationResult(
        dataset_name=dataset_name or dataset.root.name,
        split=split,
        sample_count=dataset.sample_count,
        labels=labels,
        metrics=computed,
        confusion_matrix=matrix,
        dataset_sha256=dataset.dataset_sha256,
        provenance=provenance,
        notes=RESEARCH_NOTES,
        checkpoint_sha256=checkpoint_sha256,
        checkpoint_path=str(path),
    )


def submit_evaluation(
    result: EvaluationResult,
    *,
    api_base_url: str,
    model_id: str | None = None,
    timeout: float = 30.0,
) -> dict[str, Any]:
    import httpx

    url = api_base_url.rstrip("/") + "/api/v1/evaluations"
    response = httpx.post(url, json=result.api_payload(model_id), timeout=timeout)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise RuntimeError("FastAPI returned a non-object evaluation payload.")
    return payload


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Evaluate a verified Keras checkpoint on a labeled held-out folder. "
            "Research-only; metrics are never fabricated."
        )
    )
    parser.add_argument("--checkpoint", required=True, help="Path to a .keras or .h5 checkpoint")
    parser.add_argument(
        "--dataset",
        required=True,
        help="Held-out folder containing Normal/ and Tumor/ class directories",
    )
    parser.add_argument("--dataset-name", default=None)
    parser.add_argument("--split", default="held-out")
    parser.add_argument("--sha256", default=None, help="Optional expected checkpoint SHA-256")
    parser.add_argument("--output-json", default=None, help="Optional path for the metrics JSON")
    parser.add_argument("--mlflow", action="store_true", help="Log the run to MLflow if configured")
    parser.add_argument(
        "--submit-url",
        default=None,
        help="FastAPI base URL used to POST /api/v1/evaluations",
    )
    parser.add_argument("--model-id", default=None, help="Optional FastAPI model UUID")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    ref = resolve_checkpoint_ref(model_path=args.checkpoint, expected_sha256=args.sha256)
    if ref.path is None:
        print("A local checkpoint path is required.", file=sys.stderr)
        return 2
    result = evaluate_checkpoint(
        checkpoint_path=ref.path,
        dataset_dir=args.dataset,
        dataset_name=args.dataset_name,
        split=args.split,
        expected_sha256=ref.expected_sha256,
    )
    payload = result.api_payload(args.model_id)
    print(json.dumps(payload, indent=2, default=str))

    if args.output_json:
        output_path = Path(args.output_json)
        output_path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")

    if args.mlflow:
        from ml.mlflow_tracking import log_evaluation_run

        log_evaluation_run(result)

    if args.submit_url:
        stored = submit_evaluation(
            result,
            api_base_url=args.submit_url,
            model_id=args.model_id,
        )
        print(json.dumps({"submitted": True, "evaluation_run_id": stored.get("id")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
