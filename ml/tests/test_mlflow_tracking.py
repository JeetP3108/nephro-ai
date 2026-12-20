"""MLflow local tracking store integration without hardcoded credentials."""

from __future__ import annotations

from pathlib import Path

import pytest

from ml.evaluate import EvaluationResult
from ml.mlflow_tracking import (
    get_mlflow_status,
    log_evaluation_run,
    redact_tracking_uri,
    register_model_version,
)

mlflow = pytest.importorskip("mlflow")


def _result() -> EvaluationResult:
    return EvaluationResult(
        dataset_name="fixture-holdout",
        split="held-out",
        sample_count=4,
        labels=["Normal", "Tumor"],
        metrics={
            "accuracy": 0.75,
            "precision": 0.666666,
            "recall": 1.0,
            "f1": 0.8,
            "roc_auc": 1.0,
            "pr_auc": 1.0,
            "support": 4,
            "positive_label": "Tumor",
            "true_negative": 1,
            "false_positive": 1,
            "false_negative": 0,
            "true_positive": 2,
        },
        confusion_matrix=[[1, 1], [0, 2]],
        dataset_sha256="a" * 64,
        provenance={"split": "held-out", "research_only": True},
        notes="Held-out research evaluation.",
        checkpoint_sha256="b" * 64,
        checkpoint_path="tiny.keras",
    )


def test_unconfigured_status_degrades_gracefully(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MLFLOW_TRACKING_URI", raising=False)
    status = get_mlflow_status()
    assert status.configured is False
    assert status.reachable is False
    assert "not configured" in status.message


def test_redact_tracking_uri_strips_credentials() -> None:
    redacted = redact_tracking_uri("https://user:secret@mlflow.example:443/path")
    assert redacted is not None
    assert "secret" not in redacted
    assert "user" not in redacted
    assert "mlflow.example" in redacted


def test_local_file_store_logs_evaluation_and_registers_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tracking = tmp_path / "mlruns"
    uri = tracking.as_uri()
    monkeypatch.setenv("MLFLOW_TRACKING_URI", uri)
    monkeypatch.setenv("MLFLOW_EXPERIMENT_NAME", "nephroai-test")
    monkeypatch.setenv("MLFLOW_REGISTERED_MODEL_NAME", "nephroai-test-model")

    run_id = log_evaluation_run(_result(), tracking_uri=uri, experiment_name="nephroai-test")
    assert run_id
    client = mlflow.tracking.MlflowClient(tracking_uri=uri)
    run = client.get_run(run_id)
    assert run.data.metrics["accuracy"] == pytest.approx(0.75)
    artifacts = {item.path for item in client.list_artifacts(run_id)}
    assert "confusion_matrix.json" in artifacts
    assert "model_card_metadata.json" in artifacts

    pytest.importorskip("tensorflow")
    from ml.testing import build_tiny_conv_classifier

    model = build_tiny_conv_classifier()
    mlflow.set_tracking_uri(uri)
    with mlflow.start_run() as training:
        mlflow.keras.log_model(model, artifact_path="model")
        model_uri = f"runs:/{training.info.run_id}/model"
    registered = register_model_version(
        model_uri=model_uri,
        name="nephroai-test-model",
        lifecycle_tag="research-candidate",
    )
    version = client.get_model_version("nephroai-test-model", registered.version)
    assert version.tags["lifecycle"] == "research-candidate"
    assert version.tags["research_only"] == "true"

    status = get_mlflow_status()
    assert status.configured is True
    assert status.reachable is True
    assert status.tracking_uri == uri
