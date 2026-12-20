"""Prediction request and response schemas."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

ReviewStatus = Literal["above_threshold", "requires_research_review"]


class GradCAMResponse(BaseModel):
    overlay_png_base64: str
    heatmap_png_base64: str
    target_layer: str
    target_class: str
    target_class_index: int
    colormap: str = "jet"


class PredictionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    model_id: UUID
    image_sha256: str
    image_format: str
    image_width: int
    image_height: int
    image_size_bytes: int
    predicted_label: str
    probabilities: dict[str, float]
    confidence: float
    threshold: float
    review_status: ReviewStatus
    mode: str
    research_only: bool
    disclaimer: str
    latency_ms: float
    request_id: str
    created_at: datetime
    showcase: bool = False
    include_gradcam: bool = False
    gradcam: GradCAMResponse | None = None
    gradcam_notice: str | None = None


class PredictionListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    model_id: UUID
    image_sha256: str
    image_format: str
    predicted_label: str
    confidence: float
    threshold: float
    review_status: ReviewStatus
    mode: str
    research_only: bool
    latency_ms: float
    created_at: datetime
    showcase: bool = False


class PredictForm(BaseModel):
    model_id: UUID | None = None
    threshold: float = Field(default=0.5, ge=0.0, le=1.0)
    include_gradcam: bool = False
