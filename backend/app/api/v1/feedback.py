"""Researcher feedback endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.audit import FEEDBACK_CREATED, add_audit_event
from app.core.config import Settings, get_settings
from app.core.metrics import observe_feedback
from app.core.showcase import is_showcase_session, record_visible, visible_to_visit
from app.core.visitor_session import current_session_id
from app.db.models import Prediction, ResearcherFeedback
from app.db.session import get_db
from app.schemas.common import Page
from app.schemas.feedback import PII_WARNING, FeedbackCreate, FeedbackResponse

router = APIRouter(prefix="/feedback", tags=["feedback"])


@router.post("", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
def create_feedback(
    payload: FeedbackCreate,
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> FeedbackResponse:
    if len(payload.comment) > settings.feedback_text_max_length:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=(
                "comment exceeds the maximum length of "
                f"{settings.feedback_text_max_length} characters."
            ),
        )
    prediction = db.get(Prediction, payload.prediction_id)
    session_id = current_session_id(request)
    if prediction is None or not record_visible(prediction.session_id, session_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prediction not found.",
        )
    if is_showcase_session(prediction.session_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Showcase runs are read-only.",
        )

    feedback = ResearcherFeedback(
        prediction_id=payload.prediction_id,
        category=payload.category,
        comment=payload.comment,
        session_id=session_id,
    )
    db.add(feedback)
    db.flush()
    add_audit_event(
        db,
        event_type=FEEDBACK_CREATED,
        resource_type="feedback",
        resource_id=str(feedback.id),
        request_id=getattr(request.state, "request_id", ""),
        details={
            "prediction_id": str(payload.prediction_id),
            "category": payload.category,
        },
    )
    db.commit()
    db.refresh(feedback)
    observe_feedback()
    return FeedbackResponse(
        id=feedback.id,
        prediction_id=feedback.prediction_id,
        category=feedback.category,  # type: ignore[arg-type]
        comment=feedback.comment,
        created_at=feedback.created_at,
        showcase=is_showcase_session(feedback.session_id),
        pii_warning=PII_WARNING,
    )


@router.get("", response_model=Page[FeedbackResponse])
def list_feedback(
    request: Request,
    db: Session = Depends(get_db),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    prediction_id: UUID | None = Query(default=None),
) -> Page[FeedbackResponse]:
    filters = []
    session_id = current_session_id(request)
    visibility = visible_to_visit(ResearcherFeedback.session_id, session_id)
    if visibility is not None:
        filters.append(visibility)
    if prediction_id is not None:
        filters.append(ResearcherFeedback.prediction_id == prediction_id)

    count_stmt = select(func.count()).select_from(ResearcherFeedback)
    list_stmt = select(ResearcherFeedback).order_by(ResearcherFeedback.created_at.desc())
    if filters:
        count_stmt = count_stmt.where(*filters)
        list_stmt = list_stmt.where(*filters)

    total = int(db.scalar(count_stmt) or 0)
    rows = db.scalars(list_stmt.offset((page - 1) * page_size).limit(page_size)).all()
    items = [
        FeedbackResponse(
            id=row.id,
            prediction_id=row.prediction_id,
            category=row.category,  # type: ignore[arg-type]
            comment=row.comment,
            created_at=row.created_at,
            showcase=is_showcase_session(row.session_id),
            pii_warning=PII_WARNING,
        )
        for row in rows
    ]
    return Page[FeedbackResponse](items=items, page=page, page_size=page_size, total=total)
