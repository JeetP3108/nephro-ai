"""Model registry schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ModelVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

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
