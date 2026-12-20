"""TensorFlow/Keras adapter with lazy imports and in-memory Grad-CAM."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from app.core.logging import get_logger
from app.ml.model_adapter import MODEL_DISCLAIMER, AdapterPrediction, GradCAMPayload, ModelAdapter
from app.ml.repo_path import ensure_repo_root_on_path

ensure_repo_root_on_path()

from ml.checkpoint import verify_local_checkpoint  # noqa: E402
from ml.gradcam import compute_gradcam, find_last_conv_layer  # noqa: E402
from ml.preprocessing import CLASS_NAMES, preprocess_for_inference  # noqa: E402

logger = get_logger(__name__)

GRADCAM_NOT_CONV_NOTICE = (
    "Grad-CAM is unavailable because the loaded checkpoint has no convolutional layer."
)
GRADCAM_FAILED_NOTICE = (
    "Grad-CAM could not be computed for this request. No heatmap was fabricated."
)


class TensorFlowVGG16Adapter(ModelAdapter):
    """Serve a verified Keras checkpoint. TensorFlow is imported lazily."""

    name = "TensorFlowVGG16Adapter"
    version = "0.2.0"
    adapter_type = "tensorflow-vgg16"
    mode = "model"
    research_only = True
    classes = CLASS_NAMES
    input_width = 224
    input_height = 224
    input_channels = 3
    description = (
        "Verified TensorFlow/Keras checkpoint served with shared 224×224 RGB "
        "preprocessing and 1/255.0 rescaling. Research-only; not a diagnostic device."
    )

    def __init__(
        self,
        *,
        checkpoint_path: Path | None = None,
        mlflow_model_uri: str | None = None,
        expected_sha256: str | None = None,
        model: Any | None = None,
    ) -> None:
        self._checkpoint_path = checkpoint_path
        self._mlflow_model_uri = mlflow_model_uri
        self._expected_sha256 = expected_sha256
        self._model = model
        self._checkpoint_sha256: str | None = None
        if model is None:
            self._load()

    @property
    def checkpoint_sha256(self) -> str | None:
        return self._checkpoint_sha256

    def is_ready(self) -> bool:
        return self._model is not None

    def predict(self, image_bytes: bytes, *, include_gradcam: bool = False) -> AdapterPrediction:
        if self._model is None:
            raise RuntimeError("TensorFlow adapter is not loaded.")
        batch = preprocess_for_inference(image_bytes)
        raw = np.asarray(self._model.predict(batch, verbose=0)[0], dtype=np.float64)
        probabilities = _normalize_probabilities(raw, self.classes)
        predicted_label = max(probabilities, key=probabilities.get)
        confidence = probabilities[predicted_label]
        gradcam_payload = None
        notice = None
        if include_gradcam:
            gradcam_payload, notice = self._maybe_gradcam(image_bytes, predicted_label)
        return AdapterPrediction(
            predicted_label=predicted_label,
            probabilities=probabilities,
            confidence=confidence,
            mode=self.mode,
            research_only=self.research_only,
            disclaimer=MODEL_DISCLAIMER,
            gradcam=gradcam_payload,
            gradcam_notice=notice,
        )

    def _load(self) -> None:
        tensorflow = _import_tensorflow()
        if self._checkpoint_path is not None:
            self._checkpoint_sha256 = verify_local_checkpoint(
                self._checkpoint_path,
                expected_sha256=self._expected_sha256,
            )
            self._model = tensorflow.keras.models.load_model(self._checkpoint_path)
        elif self._mlflow_model_uri:
            from ml.mlflow_tracking import load_mlflow_keras_model

            self._model = load_mlflow_keras_model(self._mlflow_model_uri)
        else:
            raise ValueError("TensorFlowVGG16Adapter requires a checkpoint path or MLflow URI.")
        _validate_model_io(self._model)

    def _maybe_gradcam(
        self,
        image_bytes: bytes,
        predicted_label: str,
    ) -> tuple[GradCAMPayload | None, str | None]:
        if find_last_conv_layer(self._model) is None:
            return None, GRADCAM_NOT_CONV_NOTICE
        try:
            class_index = list(self.classes).index(predicted_label)
            result = compute_gradcam(
                self._model,
                image_bytes,
                class_names=self.classes,
                target_class_index=class_index,
            )
        except Exception:
            logger.warning("gradcam_computation_failed", extra={"mode": self.mode})
            return None, GRADCAM_FAILED_NOTICE
        return (
            GradCAMPayload(
                overlay_png_base64=result.overlay_png_base64,
                heatmap_png_base64=result.heatmap_png_base64,
                target_layer=result.target_layer,
                target_class=result.target_class,
                target_class_index=result.target_class_index,
                colormap=result.colormap,
            ),
            None,
        )


def tensorflow_available() -> bool:
    try:
        _import_tensorflow()
    except Exception:
        return False
    return True


def _import_tensorflow() -> Any:
    import tensorflow as tf

    return tf


def _validate_model_io(model: Any) -> None:
    input_shape = getattr(model, "input_shape", None)
    if isinstance(input_shape, list):
        input_shape = input_shape[0]
    if not input_shape or tuple(input_shape[-3:]) != (224, 224, 3):
        raise ValueError(
            f"Checkpoint input shape {input_shape} is incompatible with 224×224×3 RGB input."
        )
    output_shape = getattr(model, "output_shape", None)
    if isinstance(output_shape, list):
        output_shape = output_shape[0]
    if not output_shape or int(output_shape[-1]) != 2:
        raise ValueError("Checkpoint must emit two class probabilities (Normal, Tumor).")


def _normalize_probabilities(raw: np.ndarray, classes: tuple[str, ...]) -> dict[str, float]:
    values = np.asarray(raw, dtype=np.float64).reshape(-1)
    if values.size != len(classes):
        raise ValueError("Model output width does not match the adapter class list.")
    total = float(values.sum())
    if total <= 0:
        raise ValueError("Model produced a non-positive probability vector.")
    normalized = values / total
    probabilities = {
        label: round(float(normalized[index]), 6) for index, label in enumerate(classes)
    }
    # Keep a valid distribution after rounding.
    last = classes[-1]
    probabilities[last] = round(1.0 - sum(probabilities[label] for label in classes[:-1]), 6)
    return probabilities
