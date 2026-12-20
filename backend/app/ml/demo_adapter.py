"""Deterministic demo adapter used when no verified artifact is loaded."""

from __future__ import annotations

import hashlib

from app.ml.model_adapter import AdapterPrediction, ModelAdapter

DEMO_DISCLAIMER = (
    "Demo output derived from the image SHA-256 digest. "
    "This is not a trained-model score, not clinical accuracy, and not a diagnosis."
)
DEMO_GRADCAM_NOTICE = (
    "Grad-CAM requires a loaded convolutional checkpoint and is never fabricated "
    "in Demo Mode."
)


class DemoModelAdapter(ModelAdapter):
    """Hash-based stand-in that keeps API contracts stable until a checkpoint is loaded."""

    name = "DemoModelAdapter"
    version = "0.1.0"
    adapter_type = "demo"
    mode = "demo"
    research_only = True
    classes = ("Normal", "Tumor")
    input_width = 224
    input_height = 224
    input_channels = 3
    description = (
        "Labeled demo adapter. Outputs are deterministic functions of the image digest "
        "and must not be interpreted as clinical findings."
    )

    def is_ready(self) -> bool:
        return True

    def predict(self, image_bytes: bytes, *, include_gradcam: bool = False) -> AdapterPrediction:
        digest = hashlib.sha256(image_bytes).digest()
        normal_weight = int.from_bytes(digest[0:2], "big") + 1
        tumor_weight = int.from_bytes(digest[2:4], "big") + 1
        total = normal_weight + tumor_weight
        probabilities = {
            "Normal": round(normal_weight / total, 6),
            "Tumor": round(tumor_weight / total, 6),
        }
        # Keep the distribution normalized after rounding.
        probabilities["Tumor"] = round(1.0 - probabilities["Normal"], 6)
        predicted_label = max(probabilities, key=probabilities.get)
        confidence = probabilities[predicted_label]
        notice = DEMO_GRADCAM_NOTICE if include_gradcam else None
        return AdapterPrediction(
            predicted_label=predicted_label,
            probabilities=probabilities,
            confidence=confidence,
            mode=self.mode,
            research_only=self.research_only,
            disclaimer=DEMO_DISCLAIMER,
            gradcam=None,
            gradcam_notice=notice,
        )
