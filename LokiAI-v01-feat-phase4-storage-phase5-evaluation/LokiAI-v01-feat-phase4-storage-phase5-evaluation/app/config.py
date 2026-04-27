from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.exceptions import ConfigurationError


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True)

    app_name: str = "LokiAI / NeMo Bridge Backend"
    environment: str = "development"
    upload_dir: Path = Field(default_factory=lambda: Path("uploads"))
    checkpoint_dir: Path = Field(default_factory=lambda: Path("checkpoints"))
    shrikdb_url: str | None = None
    shrikdb_client_id: str | None = None
    shrikdb_client_key: str | None = None
    inference_backend: Literal["disabled", "vllm"] = "disabled"
    evaluation_backend: Literal["disabled", "local"] = "disabled"
    vllm_base_url: str | None = None
    vllm_api_key: str | None = None
    vllm_timeout_seconds: float = Field(default=30.0, gt=0)
    vllm_model_name: str | None = None

    @field_validator("upload_dir", "checkpoint_dir", mode="before")
    @classmethod
    def validate_directory_path(cls, value: str | Path) -> Path:
        return Path(value).expanduser().resolve()

    @field_validator(
        "shrikdb_url",
        "shrikdb_client_id",
        "shrikdb_client_key",
        "vllm_base_url",
        "vllm_api_key",
        "vllm_model_name",
        mode="before",
    )
    @classmethod
    def normalize_optional_string(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        if not normalized:
            return None
        return normalized

    @field_validator("inference_backend", mode="before")
    @classmethod
    def validate_inference_backend(cls, value: str) -> str:
        normalized = value.lower()
        if normalized not in {"disabled", "vllm"}:
            raise ValueError("INFERENCE_BACKEND must be one of: disabled, vllm")
        return normalized

    @field_validator("evaluation_backend", mode="before")
    @classmethod
    def validate_evaluation_backend(cls, value: str) -> str:
        normalized = value.lower()
        if normalized not in {"disabled", "local"}:
            raise ValueError("EVALUATION_BACKEND must be one of: disabled, local")
        return normalized

    @model_validator(mode="after")
    def validate_runtime_configuration(self) -> "Settings":
        if self.upload_dir == self.checkpoint_dir:
            raise ValueError("UPLOAD_DIR and CHECKPOINT_DIR must resolve to different directories.")

        if self.vllm_base_url is not None:
            parsed = urlparse(self.vllm_base_url)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                raise ValueError("VLLM_BASE_URL must be an absolute HTTP or HTTPS URL.")
            if parsed.path not in {"", "/"} or parsed.params or parsed.query or parsed.fragment:
                raise ValueError("VLLM_BASE_URL must not include a path, query string, or fragment.")

        return self

    @property
    def shrikdb_mode(self) -> str:
        if self.shrikdb_url and self.shrikdb_client_id and self.shrikdb_client_key:
            return "real"
        return "mock"

    @classmethod
    def from_env(cls) -> "Settings":
        upload_default = cls.model_fields["upload_dir"].default_factory()
        checkpoint_default = cls.model_fields["checkpoint_dir"].default_factory()
        return cls(
            app_name=os.getenv("APP_NAME", cls.model_fields["app_name"].default),
            environment=os.getenv("ENVIRONMENT", cls.model_fields["environment"].default),
            upload_dir=os.getenv("UPLOAD_DIR", upload_default),
            checkpoint_dir=os.getenv("CHECKPOINT_DIR", checkpoint_default),
            shrikdb_url=os.getenv("SHRIKDB_URL"),
            shrikdb_client_id=os.getenv("SHRIKDB_CLIENT_ID"),
            shrikdb_client_key=os.getenv("SHRIKDB_CLIENT_KEY"),
            inference_backend=os.getenv("INFERENCE_BACKEND", cls.model_fields["inference_backend"].default),
            evaluation_backend=os.getenv("EVALUATION_BACKEND", cls.model_fields["evaluation_backend"].default),
            vllm_base_url=os.getenv("VLLM_BASE_URL"),
            vllm_api_key=os.getenv("VLLM_API_KEY"),
            vllm_timeout_seconds=os.getenv(
                "VLLM_TIMEOUT_SECONDS",
                cls.model_fields["vllm_timeout_seconds"].default,
            ),
            vllm_model_name=os.getenv("VLLM_MODEL_NAME"),
        )

    def ensure_runtime_directories(self) -> None:
        for path, env_name in (
            (self.upload_dir, "UPLOAD_DIR"),
            (self.checkpoint_dir, "CHECKPOINT_DIR"),
        ):
            try:
                path.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                raise ConfigurationError(f"{env_name} could not be created or accessed: {path}") from exc
            if not path.is_dir():
                raise ConfigurationError(f"{env_name} must point to a directory: {path}")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings.from_env()
    settings.ensure_runtime_directories()
    return settings
