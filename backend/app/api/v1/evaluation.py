"""Evaluation endpoints that never fabricate metrics."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import EVALUATION_CREATED, add_audit_event
from app.core.config import get_settings
from app.core.visitor_session import current_session_id
from app.db.models import EvaluationRun, ModelVersion
from app.db.session import get_db
from app.schemas.evaluation import (
    ConfusionMatrixResponse,
    EvaluationListResponse,
    EvaluationRunCreate,
    EvaluationRunResponse,
)

router = APIRouter(tags=["evaluation"])

EMPTY_EVALUATION_MESSAGE = (
    "No evaluation runs are stored. Metrics are not fabricated."
)
EMPTY_MATRIX_MESSAGE = (
    "No stored confusion matrix is available. Metrics are not fabricated."
)


@router.get("/evaluation", response_model=EvaluationListResponse)
def list_evaluation_runs(
    request: Request,
    db: Session = Depends(get_db),
) -> EvaluationListResponse:
    stmt = select(EvaluationRun).order_by(EvaluationRun.created_at.desc())
    session_id = current_session_id(request)
    if session_id is not None:
        stmt = stmt.where(EvaluationRun.session_id == session_id)
    runs = list(db.scalars(stmt).all())
    has_metrics = any(run.metrics for run in runs)
    if not runs:
        return EvaluationListResponse(
            runs=[],
            has_metrics=False,
            message=EMPTY_EVALUATION_MESSAGE,
        )
    return EvaluationListResponse(
        runs=[EvaluationRunResponse.model_validate(run) for run in runs],
        has_metrics=has_metrics,
        message="Stored evaluation runs." if has_metrics else EMPTY_EVALUATION_MESSAGE,
    )


@router.get("/evaluation/confusion-matrix", response_model=ConfusionMatrixResponse)
def get_confusion_matrix(
    request: Request,
    db: Session = Depends(get_db),
) -> ConfusionMatrixResponse:
    stmt = (
        select(EvaluationRun)
        .where(EvaluationRun.confusion_matrix.is_not(None))
        .order_by(EvaluationRun.created_at.desc())
        .limit(1)
    )
    session_id = current_session_id(request)
    if session_id is not None:
        stmt = stmt.where(EvaluationRun.session_id == session_id)
    run = db.scalars(stmt).first()
    if run is None or run.confusion_matrix is None:
        return ConfusionMatrixResponse(
            evaluation_run_id=None,
            labels=[],
            confusion_matrix=None,
            has_matrix=False,
            message=EMPTY_MATRIX_MESSAGE,
        )
    return ConfusionMatrixResponse(
        evaluation_run_id=run.id,
        labels=run.labels or [],
        confusion_matrix=run.confusion_matrix,
        has_matrix=True,
        message="Stored confusion matrix from the latest evaluation run.",
    )


@router.post(
    "/evaluations",
    response_model=EvaluationRunResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_evaluation_run(
    payload: EvaluationRunCreate,
    request: Request,
    db: Session = Depends(get_db),
) -> EvaluationRun:
    settings = get_settings()
    if settings.evaluations_read_only:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Evaluation submissions are disabled on the hosted demo.",
        )
    if (
        (settings.nephroai_serve_frontend or settings.app_env.lower() == "production")
        and not settings.api_key_guard_enabled
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Evaluation submissions require a configured API key in hosted mode.",
        )
    model = _resolve_model(db, payload.model_id)
    matrix_total = sum(sum(row) for row in payload.confusion_matrix)
    if matrix_total != payload.sample_count:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="sample_count must equal the sum of confusion_matrix counts.",
        )
    if payload.labels and len(payload.labels) != len(payload.confusion_matrix):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="labels length must match the confusion_matrix size.",
        )

    run = EvaluationRun(
        model_id=model.id,
        dataset_name=payload.dataset_name,
        split=payload.split,
        metrics=payload.metrics,
        confusion_matrix=payload.confusion_matrix,
        labels=payload.labels,
        sample_count=payload.sample_count,
        notes=payload.notes,
        dataset_sha256=payload.dataset_sha256,
        provenance=payload.provenance,
    )
    db.add(run)
    db.flush()
    add_audit_event(
        db,
        event_type=EVALUATION_CREATED,
        resource_type="evaluation_run",
        resource_id=str(run.id),
        request_id=getattr(request.state, "request_id", ""),
        details={
            "model_id": str(model.id),
            "dataset_name": payload.dataset_name,
            "split": payload.split,
            "sample_count": payload.sample_count,
            "dataset_sha256": payload.dataset_sha256,
        },
    )
    db.commit()
    db.refresh(run)
    return run


def _resolve_model(db: Session, model_id: UUID | None) -> ModelVersion:
    if model_id is not None:
        model = db.get(ModelVersion, model_id)
        if model is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model not found.")
        return model
    model = db.scalars(
        select(ModelVersion).where(ModelVersion.is_active.is_(True)).limit(1)
    ).first()
    if model is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No active model is registered.",
        )
    return model
