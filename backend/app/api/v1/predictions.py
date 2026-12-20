"""Stored prediction listing endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.showcase import (
    SHOWCASE_DISCLAIMER,
    is_showcase_session,
    record_visible,
    visible_to_visit,
)
from app.core.visitor_session import current_session_id
from app.db.models import Prediction
from app.db.session import get_db
from app.ml.demo_adapter import DEMO_DISCLAIMER
from app.ml.model_adapter import MODEL_DISCLAIMER
from app.schemas.common import Page
from app.schemas.predictions import PredictionListItem, PredictionResponse, ReviewStatus

router = APIRouter(prefix="/predictions", tags=["predictions"])


@router.get("", response_model=Page[PredictionListItem])
def list_predictions(
    request: Request,
    db: Session = Depends(get_db),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    model_id: UUID | None = Query(default=None),
    review_status: ReviewStatus | None = Query(default=None),
) -> Page[PredictionListItem]:
    filters = []
    session_id = current_session_id(request)
    visibility = visible_to_visit(Prediction.session_id, session_id)
    if visibility is not None:
        filters.append(visibility)
    if model_id is not None:
        filters.append(Prediction.model_id == model_id)
    if review_status is not None:
        filters.append(Prediction.review_status == review_status)

    count_stmt = select(func.count()).select_from(Prediction)
    list_stmt = select(Prediction).order_by(Prediction.created_at.desc())
    if filters:
        count_stmt = count_stmt.where(*filters)
        list_stmt = list_stmt.where(*filters)

    total = int(db.scalar(count_stmt) or 0)
    rows = db.scalars(list_stmt.offset((page - 1) * page_size).limit(page_size)).all()
    return Page[PredictionListItem](
        items=[_list_item(row) for row in rows],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.get("/{prediction_id}", response_model=PredictionResponse)
def get_prediction(
    prediction_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
) -> PredictionResponse:
    prediction = db.get(Prediction, prediction_id)
    session_id = current_session_id(request)
    if prediction is None or not record_visible(prediction.session_id, session_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prediction not found.",
        )
    showcase = is_showcase_session(prediction.session_id)
    if showcase:
        disclaimer = SHOWCASE_DISCLAIMER
    else:
        disclaimer = DEMO_DISCLAIMER if prediction.mode == "demo" else MODEL_DISCLAIMER
    return PredictionResponse(
        id=prediction.id,
        model_id=prediction.model_id,
        image_sha256=prediction.image_sha256,
        image_format=prediction.image_format,
        image_width=prediction.image_width,
        image_height=prediction.image_height,
        image_size_bytes=prediction.image_size_bytes,
        predicted_label=prediction.predicted_label,
        probabilities=prediction.probabilities,
        confidence=prediction.confidence,
        threshold=prediction.threshold,
        review_status=prediction.review_status,  # type: ignore[arg-type]
        mode=prediction.mode,
        research_only=prediction.research_only,
        disclaimer=disclaimer,
        latency_ms=prediction.latency_ms,
        request_id=prediction.request_id,
        created_at=prediction.created_at,
        showcase=showcase,
        include_gradcam=False,
        gradcam=None,
        gradcam_notice=(
            "Grad-CAM overlays are computed in memory for the current request only "
            "and are not persisted."
        ),
    )


def _list_item(row: Prediction) -> PredictionListItem:
    return PredictionListItem(
        id=row.id,
        model_id=row.model_id,
        image_sha256=row.image_sha256,
        image_format=row.image_format,
        predicted_label=row.predicted_label,
        confidence=row.confidence,
        threshold=row.threshold,
        review_status=row.review_status,  # type: ignore[arg-type]
        mode=row.mode,
        research_only=row.research_only,
        latency_ms=row.latency_ms,
        created_at=row.created_at,
        showcase=is_showcase_session(row.session_id),
    )
