"""Researcher feedback schemas."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

FeedbackCategory = Literal[
    "output_reasonable",
    "requires_investigation",
    "image_quality_issue",
    "unexpected_behavior",
    "potential_limitation",
    "usability_issue",
    "other_observation",
]

PII_WARNING = (
    "Do not include patient names, medical record numbers, dates of birth, "
    "contact details, or other personally identifiable information."
)


class FeedbackCreate(BaseModel):
    prediction_id: UUID
    category: FeedbackCategory
    comment: str = Field(min_length=1)


class FeedbackResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    prediction_id: UUID
    category: FeedbackCategory
    comment: str
    created_at: datetime
    showcase: bool = False
    pii_warning: str = PII_WARNING
