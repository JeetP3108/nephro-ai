"""Seed the active adapter identity without fabricating evaluation results."""

from __future__ import annotations

import hashlib
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.showcase import SHOWCASE_SESSION_ID
from app.db.models import ModelVersion, Prediction, ResearcherFeedback
from app.ml.model_adapter import ModelAdapter

DEMO_MODEL_ID = uuid.UUID("00000000-0000-4000-8000-000000000001")
TENSORFLOW_MODEL_ID = uuid.UUID("00000000-0000-4000-8000-000000000002")

# Fixed ids keep showcase rows stable across restarts.
_SHOWCASE_RUNS: tuple[tuple[uuid.UUID, uuid.UUID, str, dict[str, float], float, str], ...] = (
    (
        uuid.UUID("c157a001-1111-4000-8000-000000000101"),
        uuid.UUID("c157a001-1111-4000-8000-000000000201"),
        "Cyst",
        {"Cyst": 0.71, "Normal": 0.12, "Stone": 0.09, "Tumor": 0.08},
        4.2,
        "Synthetic showcase note: cyst example for research review only.",
    ),
    (
        uuid.UUID("b04a1002-1111-4000-8000-000000000102"),
        uuid.UUID("b04a1002-1111-4000-8000-000000000202"),
        "Normal",
        {"Cyst": 0.08, "Normal": 0.74, "Stone": 0.10, "Tumor": 0.08},
        3.8,
        "Synthetic showcase note: normal example for research review only.",
    ),
    (
        uuid.UUID("5704e003-1111-4000-8000-000000000103"),
        uuid.UUID("5704e003-1111-4000-8000-000000000203"),
        "Stone",
        {"Cyst": 0.11, "Normal": 0.09, "Stone": 0.69, "Tumor": 0.11},
        5.1,
        "Synthetic showcase note: stone example for research review only.",
    ),
    (
        uuid.UUID("7a304004-1111-4000-8000-000000000104"),
        uuid.UUID("7a304004-1111-4000-8000-000000000204"),
        "Tumor",
        {"Cyst": 0.07, "Normal": 0.10, "Stone": 0.08, "Tumor": 0.75},
        4.6,
        "Synthetic showcase note: tumor example for research review only.",
    ),
)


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


def seed_showcase_runs(db: Session, model: ModelVersion) -> None:
    """Insert read-only synthetic Demo Mode showcase runs when they are missing."""

    created = False
    removed_legacy = False
    legacy_ids = (
        uuid.UUID("00000000-0000-4000-8000-000000000101"),
        uuid.UUID("00000000-0000-4000-8000-000000000102"),
        uuid.UUID("00000000-0000-4000-8000-000000000103"),
        uuid.UUID("00000000-0000-4000-8000-000000000104"),
    )
    for legacy_id in legacy_ids:
        legacy = db.get(Prediction, legacy_id)
        if legacy is not None and legacy.session_id == SHOWCASE_SESSION_ID:
            for feedback in list(legacy.feedback_entries):
                db.delete(feedback)
            db.delete(legacy)
            removed_legacy = True
    if removed_legacy:
        db.flush()
    for prediction_id, feedback_id, label, probabilities, latency_ms, comment in _SHOWCASE_RUNS:
        existing = db.get(Prediction, prediction_id)
        if existing is None:
            digest = hashlib.sha256(f"nephroai-showcase-{label}".encode()).hexdigest()
            confidence = probabilities[label]
            db.add(
                Prediction(
                    id=prediction_id,
                    model_id=model.id,
                    image_sha256=digest,
                    image_format="JPEG",
                    image_width=224,
                    image_height=224,
                    image_size_bytes=4096,
                    predicted_label=label,
                    probabilities=probabilities,
                    confidence=confidence,
                    threshold=0.5,
                    review_status=(
                        "above_threshold" if confidence >= 0.5 else "requires_research_review"
                    ),
                    mode="demo",
                    research_only=True,
                    latency_ms=latency_ms,
                    request_id=f"showcase-{label.lower()}",
                    session_id=SHOWCASE_SESSION_ID,
                )
            )
            created = True
        if db.get(ResearcherFeedback, feedback_id) is None:
            db.add(
                ResearcherFeedback(
                    id=feedback_id,
                    prediction_id=prediction_id,
                    category="other_observation",
                    comment=comment,
                    session_id=SHOWCASE_SESSION_ID,
                )
            )
            created = True
    if created or removed_legacy:
        db.commit()
