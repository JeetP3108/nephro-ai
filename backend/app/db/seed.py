"""Seed the labeled demo model version if the registry is empty."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ModelVersion
from app.ml.model_adapter import ModelAdapter

DEMO_MODEL_ID = uuid.UUID("00000000-0000-4000-8000-000000000001")


def seed_model_version(db: Session, adapter: ModelAdapter) -> ModelVersion:
    existing = db.scalars(select(ModelVersion).where(ModelVersion.id == DEMO_MODEL_ID)).first()
    if existing is not None:
        return existing

    model = ModelVersion(
        id=DEMO_MODEL_ID,
        name=adapter.name,
        version=adapter.version,
        adapter_type=adapter.adapter_type,
        mode=adapter.mode,
        research_only=adapter.research_only,
        description=adapter.description,
        input_width=adapter.input_width,
        input_height=adapter.input_height,
        input_channels=adapter.input_channels,
        classes=list(adapter.classes),
        is_active=True,
    )
    db.add(model)
    db.commit()
    db.refresh(model)
    return model
