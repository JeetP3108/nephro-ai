"""Prediction request and response schemas."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

ReviewStatus = Literal["above_threshold", "requires_research_review"]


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


class PredictForm(BaseModel):
    model_id: UUID | None = None
    threshold: float = Field(default=0.5, ge=0.0, le=1.0)
