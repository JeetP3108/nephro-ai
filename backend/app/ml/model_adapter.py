"""Swappable model adapter contract."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

MODEL_DISCLAIMER = (
    "Research-only TensorFlow model output. This is not a diagnosis, not clinical "
    "validation, and not a claim of HIPAA compliance, FDA approval, or GxP certification."
)


@dataclass(frozen=True)
class GradCAMPayload:
    """In-memory Grad-CAM overlay returned to API clients. Never persisted."""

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


@dataclass(frozen=True)
class AdapterPrediction:
    """Normalized adapter output. API contracts stay stable across adapters."""

    predicted_label: str
    probabilities: dict[str, float]
    confidence: float
    mode: str
    research_only: bool
    disclaimer: str
    gradcam: GradCAMPayload | None = None
    gradcam_notice: str | None = None
    extras: dict[str, Any] = field(default_factory=dict)


class ModelAdapter(ABC):
    """Interface implemented by demo and TensorFlow/VGG16 adapters."""

    name: str
    version: str
    adapter_type: str
    mode: str
    research_only: bool
    classes: tuple[str, ...]
    input_width: int
    input_height: int
    input_channels: int
    description: str

    @abstractmethod
    def is_ready(self) -> bool:
        """Return True when the adapter can serve predictions."""

    @abstractmethod
    def predict(self, image_bytes: bytes, *, include_gradcam: bool = False) -> AdapterPrediction:
        """Run inference on validated image bytes."""
