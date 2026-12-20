"""Evaluation schemas. Empty states never invent metrics."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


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
    dataset_sha256: str | None = None
    provenance: dict[str, Any] | None = None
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


class EvaluationRunCreate(BaseModel):
    model_id: UUID | None = None
    dataset_name: str = Field(min_length=1, max_length=128)
    split: str = Field(min_length=1, max_length=64)
    metrics: dict[str, Any]
    confusion_matrix: list[list[int]]
    labels: list[str]
    sample_count: int = Field(ge=1)
    notes: str | None = None
    dataset_sha256: str | None = Field(default=None, min_length=64, max_length=64)
    provenance: dict[str, Any] | None = None

    @field_validator("metrics")
    @classmethod
    def require_accuracy(cls, value: dict[str, Any]) -> dict[str, Any]:
        if "accuracy" not in value:
            raise ValueError("metrics must include a computed accuracy value.")
        accuracy = value["accuracy"]
        if not isinstance(accuracy, (int, float)):
            raise ValueError("metrics.accuracy must be numeric.")
        return value

    @field_validator("confusion_matrix")
    @classmethod
    def matrix_is_rectangular(cls, value: list[list[int]]) -> list[list[int]]:
        if not value or any(len(row) != len(value) for row in value):
            raise ValueError("confusion_matrix must be a non-empty square matrix.")
        if any(cell < 0 for row in value for cell in row):
            raise ValueError("confusion_matrix counts must be non-negative.")
        return value
