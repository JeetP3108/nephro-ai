"""In-memory Grad-CAM for convolutional Keras classifiers.

Heatmaps and overlays are computed in memory and returned as PNG/base64.
Nothing is written to disk. Demo Mode must never call this module to invent
an explanation.
"""

from __future__ import annotations

import base64
import io
from dataclasses import dataclass
from typing import Any

import numpy as np
from PIL import Image

from ml.preprocessing import display_rgb_uint8, preprocess_for_inference

GRADCAM_UNAVAILABLE_NOTICE = (
    "Grad-CAM requires a loaded convolutional checkpoint and is never fabricated "
    "in Demo Mode."
)
GRADCAM_NOT_REQUESTED_NOTICE = None
GRADCAM_NOT_PERSISTED_NOTICE = (
    "Grad-CAM overlays are computed in memory for the current request only and "
    "are not persisted."
)


@dataclass(frozen=True)
class GradCAMResult:
    """Serializable Grad-CAM payload returned by a real convolutional model."""

    overlay_png_base64: str
    heatmap_png_base64: str
    target_layer: str
    target_class: str
    target_class_index: int
    colormap: str = "jet"

    def as_dict(self) -> dict[str, Any]:
        return {
            "overlay_png_base64": self.overlay_png_base64,
            "heatmap_png_base64": self.heatmap_png_base64,
            "target_layer": self.target_layer,
            "target_class": self.target_class,
            "target_class_index": self.target_class_index,
            "colormap": self.colormap,
        }


def find_last_conv_layer(model: Any) -> Any | None:
    """Return the last convolutional layer, searching nested models such as VGG16."""

    last_conv = None
    for layer in _iter_layers(model):
        if _is_conv_layer(layer):
            last_conv = layer
    return last_conv


def compute_gradcam(
    model: Any,
    image_bytes: bytes,
    *,
    class_names: tuple[str, ...] | list[str],
    target_class_index: int | None = None,
    layer_name: str | None = None,
) -> GradCAMResult:
    """Compute Grad-CAM for ``image_bytes`` against a loaded Keras model."""

    tensorflow = _import_tensorflow()
    conv_layer = _resolve_conv_layer(model, layer_name)
    batch = preprocess_for_inference(image_bytes)
    input_tensor = tensorflow.convert_to_tensor(batch)

    grad_model = tensorflow.keras.models.Model(
        inputs=model.inputs,
        outputs=[conv_layer.output, model.output],
    )
    with tensorflow.GradientTape() as tape:
        conv_outputs, predictions = grad_model(input_tensor, training=False)
        if target_class_index is None:
            target_class_index = int(tensorflow.argmax(predictions[0]).numpy())
        class_channel = predictions[:, target_class_index]

    grads = tape.gradient(class_channel, conv_outputs)
    if grads is None:
        raise RuntimeError("Grad-CAM gradients could not be computed for the target layer.")

    pooled_grads = tensorflow.reduce_mean(grads, axis=(0, 1, 2))
    conv_outputs = conv_outputs[0]
    heatmap = tensorflow.reduce_sum(conv_outputs * pooled_grads, axis=-1)
    heatmap = tensorflow.nn.relu(heatmap).numpy()
    heatmap = _normalize_heatmap(heatmap)

    base_rgb = display_rgb_uint8(image_bytes)
    heatmap_resized = _resize_heatmap(heatmap, base_rgb.shape[0], base_rgb.shape[1])
    heatmap_rgb = _apply_jet_colormap(heatmap_resized)
    overlay = _blend_overlay(base_rgb, heatmap_rgb)

    class_index = int(target_class_index)
    class_name = (
        class_names[class_index] if 0 <= class_index < len(class_names) else str(class_index)
    )
    return GradCAMResult(
        overlay_png_base64=_png_base64(overlay),
        heatmap_png_base64=_png_base64(heatmap_rgb),
        target_layer=str(conv_layer.name),
        target_class=class_name,
        target_class_index=class_index,
    )


def _import_tensorflow() -> Any:
    try:
        import tensorflow as tf
    except ImportError as exc:  # pragma: no cover - exercised when TF is absent
        raise RuntimeError("TensorFlow is required to compute Grad-CAM.") from exc
    return tf


def _iter_layers(model: Any) -> list[Any]:
    layers: list[Any] = []
    for layer in getattr(model, "layers", []):
        nested = getattr(layer, "layers", None)
        if nested:
            layers.extend(_iter_layers(layer))
        else:
            layers.append(layer)
    return layers


def _is_conv_layer(layer: Any) -> bool:
    name = layer.__class__.__name__.lower()
    return "conv" in name and hasattr(layer, "output")


def _resolve_conv_layer(model: Any, layer_name: str | None) -> Any:
    if layer_name:
        try:
            return model.get_layer(layer_name)
        except Exception:
            for layer in _iter_layers(model):
                if layer.name == layer_name:
                    return layer
            raise ValueError(f"Convolutional layer '{layer_name}' was not found.") from None
    conv_layer = find_last_conv_layer(model)
    if conv_layer is None:
        raise ValueError("No convolutional layer is available for Grad-CAM.")
    return conv_layer


def _normalize_heatmap(heatmap: np.ndarray) -> np.ndarray:
    heatmap = np.maximum(heatmap, 0)
    max_value = float(np.max(heatmap)) if heatmap.size else 0.0
    if max_value <= 0:
        return np.zeros_like(heatmap, dtype=np.float32)
    return (heatmap / max_value).astype(np.float32)


def _resize_heatmap(heatmap: np.ndarray, height: int, width: int) -> np.ndarray:
    image = Image.fromarray(np.uint8(np.clip(heatmap, 0, 1) * 255), mode="L")
    resized = image.resize((width, height), Image.Resampling.BILINEAR)
    return np.asarray(resized, dtype=np.float32) / 255.0


def _apply_jet_colormap(heatmap: np.ndarray) -> np.ndarray:
    """Map a [0, 1] heatmap to an RGB jet-like palette without OpenCV."""

    x = np.clip(heatmap, 0.0, 1.0)
    red = np.clip(1.5 - np.abs(4.0 * x - 3.0), 0.0, 1.0)
    green = np.clip(1.5 - np.abs(4.0 * x - 2.0), 0.0, 1.0)
    blue = np.clip(1.5 - np.abs(4.0 * x - 1.0), 0.0, 1.0)
    stacked = np.stack([red, green, blue], axis=-1)
    return np.uint8(stacked * 255)


def _blend_overlay(
    base_rgb: np.ndarray, heatmap_rgb: np.ndarray, alpha: float = 0.45
) -> np.ndarray:
    blended = (1.0 - alpha) * base_rgb.astype(np.float32) + alpha * heatmap_rgb.astype(np.float32)
    return np.uint8(np.clip(blended, 0, 255))


def _png_base64(array: np.ndarray) -> str:
    image = Image.fromarray(array)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")
