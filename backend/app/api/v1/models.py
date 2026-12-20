"""Model listing endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ModelVersion
from app.db.session import get_db
from app.schemas.models import ModelVersionResponse

router = APIRouter(prefix="/models", tags=["models"])


@router.get("", response_model=list[ModelVersionResponse])
def list_models(db: Session = Depends(get_db)) -> list[ModelVersion]:
    return list(db.scalars(select(ModelVersion).order_by(ModelVersion.created_at.asc())).all())


@router.get("/{model_id}", response_model=ModelVersionResponse)
def get_model(model_id: UUID, db: Session = Depends(get_db)) -> ModelVersion:
    model = db.get(ModelVersion, model_id)
    if model is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model not found.")
    return model
