from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class InferenceGenerateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_id: str = Field(min_length=1)
    model_id: str | None = None
    checkpoint_id: str | None = None
    prompt: str = Field(min_length=1)
    max_tokens: int = Field(default=256, ge=1, le=4096)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    top_p: float = Field(default=1.0, gt=0.0, le=1.0)
    stream: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_target_selection(self) -> "InferenceGenerateRequest":
        if bool(self.model_id) == bool(self.checkpoint_id):
            raise ValueError("Exactly one of model_id or checkpoint_id must be provided.")
        if self.stream:
            raise ValueError("Streaming inference is not implemented in Day 3.")
        return self


class InferenceUsageResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None


class InferenceGenerateResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_id: str
    backend: str
    backend_model: str | None = None
    project_id: str
    model_id: str | None = None
    checkpoint_id: str | None = None
    output_text: str
    finish_reason: str | None = None
    usage: InferenceUsageResponse
    timestamp: str


class InferenceHealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    backend: str
    enabled: bool
    configured: bool
    streaming_supported: bool
    backend_model: str | None = None
    base_url: str | None = None
    timeout_seconds: float | None = None
