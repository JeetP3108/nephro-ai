"""Evaluation schemas. Empty states never invent metrics."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class EvaluationRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    model_id: UUID
    dataset_name: str
    split: str
    metrics: dict[str, Any] | None
    confusion_matrix: list[list[int]] | None
    labels: list[str] | None
    sample_count: int | None
    notes: str | None
    created_at: datetime


class EvaluationListResponse(BaseModel):
    runs: list[EvaluationRunResponse]
    has_metrics: bool
    message: str


class ConfusionMatrixResponse(BaseModel):
    evaluation_run_id: UUID | None
    labels: list[str]
    confusion_matrix: list[list[int]] | None
    has_matrix: bool
    message: str
