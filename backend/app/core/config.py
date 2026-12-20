"""Environment-based application settings."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_REPO_ROOT = _BACKEND_DIR.parent


class Settings(BaseSettings):
    """Runtime configuration loaded from the environment."""

    model_config = SettingsConfigDict(
        env_file=(_REPO_ROOT / ".env", _BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "NephroAI"
    app_env: str = "development"
    log_level: str = "INFO"
    database_url: str = "sqlite:///./data/nephroai.db"
    cors_origins: str = (
        "http://localhost:5173,http://localhost:3000,http://localhost:8501,http://localhost:8050"
    )
    max_upload_bytes: int = Field(default=10_485_760, ge=1)
    min_image_dimension: int = Field(default=32, ge=1)
    max_image_dimension: int = Field(default=4096, ge=1)
    default_prediction_threshold: float = Field(default=0.5, ge=0.0, le=1.0)
    feedback_text_max_length: int = Field(default=2000, ge=1)
    model_artifact_path: str = ""
    nephroai_model_path: str = ""
    nephroai_model_sha256: str = ""
    nephroai_mlflow_model_uri: str = ""
    mlflow_tracking_uri: str = ""
    mlflow_experiment_name: str = "nephroai-research"
    mlflow_registered_model_name: str = "nephroai-vgg16"
    nephroai_metrics_enabled: bool = True
    nephroai_rate_limit_enabled: bool = True
    nephroai_rate_limit_per_minute: int = Field(default=60, ge=1)
    nephroai_api_key: str = ""
    max_image_pixels: int = Field(default=16_777_216, ge=1)
    nephroai_serve_frontend: bool = False
    nephroai_frontend_dist: str = ""
    nephroai_run_migrations: bool = False
    nephroai_session_scoping: bool = False
    nephroai_evaluations_read_only: bool = False

    @property
    def resolved_model_path(self) -> str:
        return self.nephroai_model_path.strip() or self.model_artifact_path.strip()

    @field_validator("database_url")
    @classmethod
    def default_blank_database_url(cls, value: str) -> str:
        if not value.strip():
            return "sqlite:///./data/nephroai.db"
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]
        if self.app_env.lower() == "production":
            return [origin for origin in origins if origin != "*"]
        return origins

    @property
    def metrics_enabled(self) -> bool:
        return self.nephroai_metrics_enabled

    @property
    def session_scoping_enabled(self) -> bool:
        """Visit isolation is opt-in. The hosted demo turns it on."""

        return self.nephroai_session_scoping

    @property
    def evaluations_read_only(self) -> bool:
        """Block public evaluation writes on the hosted demo unless a key is set."""

        if self.nephroai_evaluations_read_only:
            return True
        hosted = self.nephroai_serve_frontend or self.app_env.lower() == "production"
        return hosted and not self.api_key_guard_enabled

    @property
    def rate_limit_enabled(self) -> bool:
        return self.nephroai_rate_limit_enabled

    @property
    def rate_limit_per_minute(self) -> int:
        return self.nephroai_rate_limit_per_minute

    @property
    def api_key_guard_enabled(self) -> bool:
        return bool(self.nephroai_api_key.strip())

    @property
    def resolved_api_key(self) -> str:
        return self.nephroai_api_key.strip()

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()
