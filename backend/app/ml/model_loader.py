"""Load and cache the active model adapter once per worker."""

from __future__ import annotations

from app.core.config import Settings
from app.core.logging import get_logger
from app.ml.demo_adapter import DemoModelAdapter
from app.ml.model_adapter import ModelAdapter
from app.ml.repo_path import ensure_repo_root_on_path

ensure_repo_root_on_path()

from ml.checkpoint import resolve_checkpoint_ref  # noqa: E402

logger = get_logger(__name__)


class ModelRegistryLoader:
    """Select TensorFlowVGG16Adapter when a verified checkpoint loads; else demo."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._adapter: ModelAdapter | None = None

    def load(self) -> ModelAdapter:
        if self._adapter is not None:
            return self._adapter

        ref = resolve_checkpoint_ref(
            model_path=self._settings.nephroai_model_path,
            artifact_path=self._settings.model_artifact_path,
            mlflow_model_uri=self._settings.nephroai_mlflow_model_uri,
            expected_sha256=self._settings.nephroai_model_sha256,
        )
        if not ref.configured:
            logger.info(
                "No verified trained model artifact is loaded; using DemoModelAdapter.",
                extra={"artifact_configured": False},
            )
            self._adapter = DemoModelAdapter()
            return self._adapter

        try:
            from app.ml.tensorflow_adapter import TensorFlowVGG16Adapter, tensorflow_available

            if not tensorflow_available():
                raise RuntimeError("TensorFlow is not installed.")
            adapter = TensorFlowVGG16Adapter(
                checkpoint_path=ref.path,
                mlflow_model_uri=ref.mlflow_uri if ref.path is None else None,
                expected_sha256=ref.expected_sha256,
            )
            if not adapter.is_ready():
                raise RuntimeError("TensorFlow adapter failed to become ready.")
            logger.info(
                "Loaded verified TensorFlow checkpoint.",
                extra={
                    "adapter": adapter.name,
                    "mode": adapter.mode,
                    "checkpoint_source": ref.source,
                    "checkpoint_sha256": adapter.checkpoint_sha256,
                },
            )
            self._adapter = adapter
            return self._adapter
        except Exception as exc:
            logger.warning(
                "Verified checkpoint could not be loaded; falling back to DemoModelAdapter.",
                extra={
                    "artifact_configured": True,
                    "checkpoint_source": ref.source,
                    "reason": exc.__class__.__name__,
                },
            )
            self._adapter = DemoModelAdapter()
            return self._adapter

    @property
    def adapter(self) -> ModelAdapter:
        if self._adapter is None:
            return self.load()
        return self._adapter
