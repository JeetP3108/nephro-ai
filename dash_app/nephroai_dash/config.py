"""Runtime configuration for the Dash analytics client."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_APP_DIR = Path(__file__).resolve().parents[1]
_REPO_ROOT = _APP_DIR.parent

DEFAULT_API_BASE_URL = "http://localhost:8000"
RESEARCH_DISCLAIMER = "Research use only. Not intended for clinical diagnosis."
EMPTY_EVALUATION_TITLE = (
    "No verified held-out evaluation runs recorded yet — metrics are never fabricated"
)
PII_WARNING = (
    "Do not include patient names, medical record numbers, dates of birth, "
    "contact details, or other personally identifiable information."
)


class DashSettings(BaseSettings):
    """Environment settings. Secrets are never stored in source."""

    model_config = SettingsConfigDict(
        env_file=(_REPO_ROOT / ".env", _APP_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    nephroai_api_base_url: str = Field(default=DEFAULT_API_BASE_URL, alias="NEPHROAI_API_BASE_URL")
    nephroai_api_key: str = Field(default="", alias="NEPHROAI_API_KEY")
    api_timeout_seconds: float = Field(default=20.0, ge=1.0)
    dash_host: str = Field(default="0.0.0.0", alias="DASH_HOST")
    dash_port: int = Field(default=8050, alias="DASH_PORT")


@lru_cache
def get_settings() -> DashSettings:
    return DashSettings()


def get_api_base_url() -> str:
    configured = os.environ.get("NEPHROAI_API_BASE_URL", "").strip()
    if configured:
        return configured.rstrip("/")
    return get_settings().nephroai_api_base_url.rstrip("/")
