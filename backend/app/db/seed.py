"""Seed the active adapter identity without fabricating evaluation results."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ModelVersion
from app.ml.model_adapter import ModelAdapter

DEMO_MODEL_ID = uuid.UUID("00000000-0000-4000-8000-000000000001")
TENSORFLOW_MODEL_ID = uuid.UUID("00000000-0000-4000-8000-000000000002")


def seed_model_version(db: Session, adapter: ModelAdapter) -> ModelVersion:
    target_id = DEMO_MODEL_ID if adapter.mode == "demo" else TENSORFLOW_MODEL_ID
    existing = db.scalars(select(ModelVersion).where(ModelVersion.id == target_id)).first()
    if existing is None:
        existing = db.scalars(
            select(ModelVersion).where(
                ModelVersion.name == adapter.name,
                ModelVersion.version == adapter.version,
            )
        ).first()

    for row in db.scalars(select(ModelVersion)).all():
        row.is_active = False

    if existing is None:
        existing = ModelVersion(
            id=target_id,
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
        db.add(existing)
    else:
        existing.name = adapter.name
        existing.version = adapter.version
        existing.adapter_type = adapter.adapter_type
        existing.mode = adapter.mode
        existing.research_only = adapter.research_only
        existing.description = adapter.description
        existing.input_width = adapter.input_width
        existing.input_height = adapter.input_height
        existing.input_channels = adapter.input_channels
        existing.classes = list(adapter.classes)
        existing.is_active = True

    db.commit()
    db.refresh(existing)
    return existing
