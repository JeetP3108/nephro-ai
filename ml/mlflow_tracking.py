"""MLflow experiment tracking and model registry helpers.

Tracking URIs and credentials come from the environment. This module never
hardcodes MLflow or DagsHub secrets. Registry presence is not clinical
validation.
"""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse, urlunparse

from ml.evaluate import EvaluationResult

DEFAULT_EXPERIMENT = "nephroai-research"
DEFAULT_REGISTERED_MODEL = "nephroai-vgg16"
RESEARCH_TAGS = {
    "research_only": "true",
    "clinical_validation": "false",
    "lifecycle_allowed": "research-candidate,archived",
}


@dataclass(frozen=True)
class MLflowStatus:
    configured: bool
    tracking_uri: str | None
    reachable: bool
    experiment_name: str | None
    registered_model_name: str | None
    message: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "configured": self.configured,
            "tracking_uri": self.tracking_uri,
            "reachable": self.reachable,
            "experiment_name": self.experiment_name,
            "registered_model_name": self.registered_model_name,
            "message": self.message,
        }


def get_tracking_uri() -> str | None:
    value = os.environ.get("MLFLOW_TRACKING_URI", "").strip()
    return value or None


def get_experiment_name() -> str:
    configured = os.environ.get("MLFLOW_EXPERIMENT_NAME", DEFAULT_EXPERIMENT).strip()
    return configured or DEFAULT_EXPERIMENT


def get_registered_model_name() -> str:
    return (
        os.environ.get("MLFLOW_REGISTERED_MODEL_NAME", DEFAULT_REGISTERED_MODEL).strip()
        or DEFAULT_REGISTERED_MODEL
    )


def redact_tracking_uri(uri: str | None) -> str | None:
    """Strip credentials from a tracking URI before logging or API responses."""

    if not uri:
        return None
    parsed = urlparse(uri)
    if parsed.username or parsed.password:
        host = parsed.hostname or ""
        if parsed.port:
            host = f"{host}:{parsed.port}"
        netloc = host
        redacted = parsed._replace(netloc=netloc)
        return urlunparse(redacted)
    return uri


def mlflow_available() -> bool:
    try:
        import mlflow  # noqa: F401
    except ImportError:
        return False
    return True


def configure_tracking(tracking_uri: str | None = None) -> str | None:
    uri = (tracking_uri or get_tracking_uri() or "").strip() or None
    if not uri:
        return None
    import mlflow

    mlflow.set_tracking_uri(uri)
    if uri.startswith("file:") or "://" not in uri:
        # MLflow 3 keeps the filesystem backend behind an explicit opt-in.
        os.environ.setdefault("MLFLOW_ALLOW_FILE_STORE", "true")
    return uri


def get_mlflow_status() -> MLflowStatus:
    uri = get_tracking_uri()
    experiment = get_experiment_name()
    registered = get_registered_model_name()
    if not uri:
        return MLflowStatus(
            configured=False,
            tracking_uri=None,
            reachable=False,
            experiment_name=experiment,
            registered_model_name=registered,
            message="MLflow is not configured. Set MLFLOW_TRACKING_URI to enable tracking.",
        )
    if not mlflow_available():
        return MLflowStatus(
            configured=True,
            tracking_uri=redact_tracking_uri(uri),
            reachable=False,
            experiment_name=experiment,
            registered_model_name=registered,
            message="MLFLOW_TRACKING_URI is set, but the mlflow package is not installed.",
        )
    try:
        import mlflow

        configure_tracking(uri)
        mlflow.search_experiments(max_results=1)
        return MLflowStatus(
            configured=True,
            tracking_uri=redact_tracking_uri(uri),
            reachable=True,
            experiment_name=experiment,
            registered_model_name=registered,
            message="MLflow tracking is configured. Registry presence is not clinical validation.",
        )
    except Exception as exc:
        return MLflowStatus(
            configured=True,
            tracking_uri=redact_tracking_uri(uri),
            reachable=False,
            experiment_name=experiment,
            registered_model_name=registered,
            message=f"MLflow tracking URI is configured but unreachable: {exc.__class__.__name__}.",
        )


def log_evaluation_run(
    result: EvaluationResult,
    *,
    tracking_uri: str | None = None,
    experiment_name: str | None = None,
    extra_params: dict[str, Any] | None = None,
) -> str | None:
    """Log evaluation params, metrics, and confusion-matrix artifacts.

    Returns the MLflow run id, or ``None`` when tracking is unconfigured.
    """

    uri = configure_tracking(tracking_uri)
    if not uri:
        return None
    import mlflow

    mlflow.set_experiment(experiment_name or get_experiment_name())
    with mlflow.start_run(run_name=f"eval-{result.dataset_name}-{result.split}") as run:
        mlflow.set_tags({**RESEARCH_TAGS, "run_type": "held-out-evaluation"})
        params = {
            "dataset_name": result.dataset_name,
            "split": result.split,
            "sample_count": result.sample_count,
            "dataset_sha256": result.dataset_sha256,
            "checkpoint_sha256": result.checkpoint_sha256 or "",
            "preprocessing_rescale": "1/255.0",
            "image_size": "224x224x3",
        }
        if extra_params:
            params.update({key: str(value) for key, value in extra_params.items()})
        mlflow.log_params(params)
        numeric_metrics = {
            key: float(value)
            for key, value in result.metrics.items()
            if isinstance(value, (int, float)) and value is not None
        }
        if numeric_metrics:
            mlflow.log_metrics(numeric_metrics)
        _log_json_artifact("confusion_matrix.json", {
            "labels": result.labels,
            "confusion_matrix": result.confusion_matrix,
        })
        _log_json_artifact("evaluation_metrics.json", result.api_payload())
        _log_json_artifact("dataset_provenance.json", result.provenance)
        _log_model_card_metadata()
        return run.info.run_id


def log_training_run(
    *,
    params: dict[str, Any],
    metrics: dict[str, float],
    tracking_uri: str | None = None,
    experiment_name: str | None = None,
    model: Any | None = None,
    registered_model_name: str | None = None,
    lifecycle_tag: str = "research-candidate",
) -> str | None:
    """Log a training run and optionally register a research-candidate model."""

    uri = configure_tracking(tracking_uri)
    if not uri:
        return None
    import mlflow

    if lifecycle_tag not in {"research-candidate", "archived"}:
        raise ValueError("lifecycle_tag must be 'research-candidate' or 'archived'.")

    mlflow.set_experiment(experiment_name or get_experiment_name())
    with mlflow.start_run(run_name="training") as run:
        mlflow.set_tags({**RESEARCH_TAGS, "run_type": "training", "lifecycle": lifecycle_tag})
        mlflow.log_params({key: str(value) for key, value in params.items()})
        mlflow.log_metrics(metrics)
        _log_model_card_metadata()
        if model is not None:
            mlflow.keras.log_model(model, artifact_path="model")
            if registered_model_name or get_registered_model_name():
                register_model_version(
                    model_uri=f"runs:/{run.info.run_id}/model",
                    name=registered_model_name or get_registered_model_name(),
                    lifecycle_tag=lifecycle_tag,
                )
        return run.info.run_id


def register_model_version(
    *,
    model_uri: str,
    name: str | None = None,
    lifecycle_tag: str = "research-candidate",
) -> Any:
    """Register a model version with a research lifecycle tag."""

    if lifecycle_tag not in {"research-candidate", "archived"}:
        raise ValueError("lifecycle_tag must be 'research-candidate' or 'archived'.")
    configure_tracking()
    import mlflow
    from mlflow.tracking import MlflowClient

    registered_name = name or get_registered_model_name()
    result = mlflow.register_model(model_uri, registered_name)
    client = MlflowClient()
    client.set_model_version_tag(registered_name, result.version, "lifecycle", lifecycle_tag)
    client.set_model_version_tag(registered_name, result.version, "research_only", "true")
    client.set_registered_model_tag(registered_name, "clinical_validation", "false")
    return result


def archive_model_version(*, name: str, version: str) -> None:
    configure_tracking()
    from mlflow.tracking import MlflowClient

    client = MlflowClient()
    client.set_model_version_tag(name, version, "lifecycle", "archived")


def load_mlflow_keras_model(model_uri: str) -> Any:
    configure_tracking()
    try:
        import mlflow.keras
    except ImportError as exc:
        raise RuntimeError(
            "mlflow and TensorFlow are required to load an MLflow model URI."
        ) from exc
    return mlflow.keras.load_model(model_uri)


def _log_json_artifact(filename: str, payload: dict[str, Any]) -> None:
    import mlflow

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / filename
        path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
        mlflow.log_artifact(str(path))


def _log_model_card_metadata() -> None:
    import mlflow

    card = {
        "project": "NephroAI",
        "research_only": True,
        "clinical_use": False,
        "regulatory_claims": {
            "hipaa_compliance": False,
            "fda_approval": False,
            "gxp_certification": False,
            "clinical_validation": False,
        },
        "classes": ["Normal", "Tumor"],
        "input": "224x224x3 RGB, rescale 1/255.0",
        "notes": (
            "Research workbench metadata only. Registry presence is not clinical validation."
        ),
    }
    _log_json_artifact("model_card_metadata.json", card)
    mlflow.set_tag("research_only", "true")
