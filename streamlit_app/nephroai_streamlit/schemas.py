"""Pydantic contracts matching FastAPI /api/v1 schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Generic, Literal, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

ReviewStatus = Literal["above_threshold", "requires_research_review"]
FeedbackCategory = Literal[
    "output_reasonable",
    "requires_investigation",
    "image_quality_issue",
    "unexpected_behavior",
    "potential_limitation",
    "usability_issue",
    "other_observation",
]

FEEDBACK_CATEGORIES: tuple[FeedbackCategory, ...] = (
    "output_reasonable",
    "requires_investigation",
    "image_quality_issue",
    "unexpected_behavior",
    "potential_limitation",
    "usability_issue",
    "other_observation",
)

FEEDBACK_CATEGORY_LABELS: dict[FeedbackCategory, str] = {
    "output_reasonable": "Output reasonable",
    "requires_investigation": "Requires investigation",
    "image_quality_issue": "Image quality issue",
    "unexpected_behavior": "Unexpected behavior",
    "potential_limitation": "Potential limitation",
    "usability_issue": "Usability issue",
    "other_observation": "Other observation",
}

T = TypeVar("T")


class HealthResponse(BaseModel):
    status: str
    service: str


class ReadyResponse(BaseModel):
    status: str
    database: bool
    model_adapter: bool
    adapter_mode: str
    research_only: bool


class Page(BaseModel, Generic[T]):
    items: list[T]
    page: int = Field(ge=1)
    page_size: int = Field(ge=1)
    total: int = Field(ge=0)


class ModelVersionResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: UUID
    name: str
    version: str
    adapter_type: str
    mode: str
    research_only: bool
    description: str
    input_width: int
    input_height: int
    input_channels: int
    classes: list[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime


class GradCAMResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    overlay_png_base64: str
    heatmap_png_base64: str
    target_layer: str
    target_class: str
    target_class_index: int
    colormap: str = "jet"


class PredictionResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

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
    include_gradcam: bool = False
    gradcam: GradCAMResponse | None = None
    gradcam_notice: str | None = None


class PredictionListItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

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


class EvaluationRunResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: UUID
    model_id: UUID
    dataset_name: str
    split: str
    metrics: dict[str, Any] | None
    confusion_matrix: list[list[int]] | None
    labels: list[str] | None
    sample_count: int | None
    notes: str | None
    dataset_sha256: str | None = None
    provenance: dict[str, Any] | None = None
    created_at: datetime


class EvaluationListResponse(BaseModel):
    runs: list[EvaluationRunResponse]
    has_metrics: bool
    message: str


class FeedbackCreate(BaseModel):
    prediction_id: UUID
    category: FeedbackCategory
    comment: str = Field(min_length=1)


class FeedbackResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: UUID
    prediction_id: UUID
    category: FeedbackCategory
    comment: str
    created_at: datetime
    pii_warning: str


class LatencyStats(BaseModel):
    count: int
    min_ms: float
    max_ms: float
    mean_ms: float
    p50_ms: float
    p95_ms: float


class SystemStatsResponse(BaseModel):
    prediction_count: int
    feedback_count: int
    evaluation_run_count: int
    model_count: int
    review_status_counts: dict[str, int]
    latency_ms: LatencyStats | None
    message: str
