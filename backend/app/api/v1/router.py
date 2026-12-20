"""Aggregate API v1 routers."""

from fastapi import APIRouter

from app.api.v1 import evaluation, feedback, models, predict, predictions, system

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(models.router)
api_router.include_router(predict.router)
api_router.include_router(predictions.router)
api_router.include_router(evaluation.router)
api_router.include_router(feedback.router)
api_router.include_router(system.router)
