"""Image prediction endpoint. Raw bytes are never persisted."""

from __future__ import annotations

import time
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import PREDICTION_CREATED, UPLOAD_REJECTED, add_audit_event
from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.core.metrics import observe_inference, observe_prediction, observe_upload_rejection
from app.core.security import UploadValidationError, validate_image_bytes
from app.core.visitor_session import current_session_id
from app.db.models import ModelVersion, Prediction
from app.db.session import get_db
from app.ml.model_loader import ModelRegistryLoader
from app.schemas.predictions import GradCAMResponse, PredictionResponse

router = APIRouter(tags=["predict"])
logger = get_logger(__name__)


def _review_status(confidence: float, threshold: float) -> str:
    if confidence >= threshold:
        return "above_threshold"
    return "requires_research_review"


@router.post("/predict", response_model=PredictionResponse, status_code=status.HTTP_201_CREATED)
async def predict(
    request: Request,
    file: UploadFile = File(...),
    model_id: UUID | None = Form(default=None),
    threshold: float | None = Form(default=None),
    include_gradcam: bool = Form(default=False),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> PredictionResponse:
    started = time.perf_counter()
    request_id = getattr(request.state, "request_id", "")
    resolved_threshold = (
        settings.default_prediction_threshold if threshold is None else threshold
    )
    if resolved_threshold < 0.0 or resolved_threshold > 1.0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="threshold must be between 0.0 and 1.0.",
        )

    payload = await file.read(settings.max_upload_bytes + 1)
    try:
        validated = validate_image_bytes(payload, settings)
    except UploadValidationError as exc:
        observe_upload_rejection(exc.code)
        add_audit_event(
            db,
            event_type=UPLOAD_REJECTED,
            resource_type="upload",
            request_id=request_id,
            details={"reason": exc.code, "size_bytes": len(payload)},
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": exc.message, "code": exc.code},
        ) from exc

    model_row = _resolve_model(db, model_id)
    loader: ModelRegistryLoader = request.app.state.model_loader
    adapter = loader.adapter
    inference_started = time.perf_counter()
    adapter_result = adapter.predict(payload, include_gradcam=include_gradcam)
    observe_inference(
        adapter_mode=adapter_result.mode,
        duration_seconds=time.perf_counter() - inference_started,
    )
    latency_ms = round((time.perf_counter() - started) * 1000, 3)
    review_status = _review_status(adapter_result.confidence, resolved_threshold)

    prediction = Prediction(
        model_id=model_row.id,
        image_sha256=validated.sha256,
        image_format=validated.image_format,
        image_width=validated.width,
        image_height=validated.height,
        image_size_bytes=validated.size_bytes,
        predicted_label=adapter_result.predicted_label,
        probabilities=adapter_result.probabilities,
        confidence=adapter_result.confidence,
        threshold=resolved_threshold,
        review_status=review_status,
        mode=adapter_result.mode,
        research_only=adapter_result.research_only,
        latency_ms=latency_ms,
        request_id=request_id,
        session_id=current_session_id(request),
    )
    db.add(prediction)
    db.flush()
    add_audit_event(
        db,
        event_type=PREDICTION_CREATED,
        resource_type="prediction",
        resource_id=str(prediction.id),
        request_id=request_id,
        details={
            "model_id": str(model_row.id),
            "image_sha256": validated.sha256,
            "image_format": validated.image_format,
            "review_status": review_status,
            "mode": adapter_result.mode,
            "include_gradcam": include_gradcam,
            "gradcam_returned": adapter_result.gradcam is not None,
        },
    )
    db.commit()
    db.refresh(prediction)
    observe_prediction(
        predicted_label=prediction.predicted_label,
        adapter_mode=prediction.mode,
        requires_review=review_status == "requires_research_review",
    )
    logger.info(
        "prediction_created",
        extra={
            "request_id": request_id,
            "prediction_id": str(prediction.id),
            "image_sha256": validated.sha256,
            "mode": adapter_result.mode,
            "include_gradcam": include_gradcam,
        },
    )
    gradcam = (
        GradCAMResponse.model_validate(adapter_result.gradcam.as_dict())
        if adapter_result.gradcam is not None
        else None
    )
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
        disclaimer=adapter_result.disclaimer,
        latency_ms=prediction.latency_ms,
        request_id=prediction.request_id,
        created_at=prediction.created_at,
        include_gradcam=include_gradcam,
        gradcam=gradcam,
        gradcam_notice=adapter_result.gradcam_notice,
    )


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
