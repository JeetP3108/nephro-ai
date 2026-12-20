"""Swappable model adapter contract."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class AdapterPrediction:
    """Normalized adapter output. API contracts stay stable across adapters."""

    predicted_label: str
    probabilities: dict[str, float]
    confidence: float
    mode: str
    research_only: bool
    disclaimer: str


class ModelAdapter(ABC):
    """Interface implemented by demo and future TensorFlow/VGG16 adapters."""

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
    def predict(self, image_bytes: bytes) -> AdapterPrediction:
        """Run inference on validated image bytes."""
