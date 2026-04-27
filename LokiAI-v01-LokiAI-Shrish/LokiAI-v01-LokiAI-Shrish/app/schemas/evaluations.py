from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class EvaluationCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_id: str = Field(min_length=1)
    evaluation_type: str = Field(min_length=1, max_length=100)
    dataset_id: str | None = None
    model_id: str | None = None
    checkpoint_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("project_id", "evaluation_type", mode="before")
    @classmethod
    def validate_required_string(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Field must contain non-whitespace characters.")
        return normalized

    @field_validator("dataset_id", "model_id", "checkpoint_id", mode="before")
    @classmethod
    def validate_optional_identifier(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        if not normalized:
            raise ValueError("Identifier fields must contain non-whitespace characters when provided.")
        return normalized

    @model_validator(mode="after")
    def validate_target_selection(self) -> "EvaluationCreateRequest":
        if bool(self.model_id) == bool(self.checkpoint_id):
            raise ValueError("Exactly one of model_id or checkpoint_id must be provided.")
        return self


class EvaluationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    project_id: str
    evaluation_type: str
    status: str
    created_at: str
    created_by: str
    dataset_id: str | None = None
    model_id: str | None = None
    checkpoint_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    started_at: str | None = None
    completed_at: str | None = None
    failed_at: str | None = None
    error_message: str | None = None
    result_summary: str | None = None
    metrics: dict[str, Any] = Field(default_factory=dict)
