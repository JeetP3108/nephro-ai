"""Shared FastAPI dependencies."""

from fastapi import Request
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.ml.model_adapter import ModelAdapter
from app.ml.model_loader import ModelRegistryLoader


def get_request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "")


def get_app_settings() -> Settings:
    return get_settings()


def get_model_loader(request: Request) -> ModelRegistryLoader:
    return request.app.state.model_loader


def get_adapter(request: Request) -> ModelAdapter:
    loader: ModelRegistryLoader = request.app.state.model_loader
    return loader.adapter


__all__ = [
    "Session",
    "get_adapter",
    "get_app_settings",
    "get_db",
    "get_model_loader",
    "get_request_id",
]
