"""Evaluation endpoints that never fabricate metrics."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import EvaluationRun
from app.db.session import get_db
from app.schemas.evaluation import (
    ConfusionMatrixResponse,
    EvaluationListResponse,
    EvaluationRunResponse,
)

router = APIRouter(prefix="/evaluation", tags=["evaluation"])

EMPTY_EVALUATION_MESSAGE = (
    "No evaluation runs are stored. Metrics are not fabricated."
)
EMPTY_MATRIX_MESSAGE = (
    "No stored confusion matrix is available. Metrics are not fabricated."
)


@router.get("", response_model=EvaluationListResponse)
def list_evaluation_runs(db: Session = Depends(get_db)) -> EvaluationListResponse:
    runs = list(
        db.scalars(select(EvaluationRun).order_by(EvaluationRun.created_at.desc())).all()
    )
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


@router.get("/confusion-matrix", response_model=ConfusionMatrixResponse)
def get_confusion_matrix(db: Session = Depends(get_db)) -> ConfusionMatrixResponse:
    run = db.scalars(
        select(EvaluationRun)
        .where(EvaluationRun.confusion_matrix.is_not(None))
        .order_by(EvaluationRun.created_at.desc())
        .limit(1)
    ).first()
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
