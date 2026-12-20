"""Load and cache the active model adapter once per worker."""

from __future__ import annotations

from pathlib import Path

from app.core.config import Settings
from app.core.logging import get_logger
from app.ml.demo_adapter import DemoModelAdapter
from app.ml.model_adapter import ModelAdapter

logger = get_logger(__name__)


class ModelRegistryLoader:
    """Select DemoModelAdapter unless a verified artifact path is configured.

    Phase 2 will plug TensorFlow/VGG16 into this loader without changing API contracts.
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._adapter: ModelAdapter | None = None

    def load(self) -> ModelAdapter:
        if self._adapter is not None:
            return self._adapter

        artifact_path = self._settings.model_artifact_path.strip()
        if artifact_path and Path(artifact_path).is_file():
            logger.info(
                "Verified artifact loading is reserved for Phase 2; using DemoModelAdapter.",
                extra={"artifact_configured": True},
            )
        else:
            logger.info(
                "No verified trained model artifact is loaded; using DemoModelAdapter.",
                extra={"artifact_configured": False},
            )

        self._adapter = DemoModelAdapter()
        return self._adapter

    @property
    def adapter(self) -> ModelAdapter:
        if self._adapter is None:
            return self.load()
        return self._adapter
