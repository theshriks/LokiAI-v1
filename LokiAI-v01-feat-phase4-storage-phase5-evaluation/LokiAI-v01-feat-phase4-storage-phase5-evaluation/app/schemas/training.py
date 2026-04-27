from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class TrainingJobCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_id: str = Field(min_length=1)


class TrainingJobResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    project_id: str
    status: str
    started_at: str
    started_by: str
    completed_at: str | None = None
    failed_at: str | None = None
    current_step: str | None = None
    error_message: str | None = None
    step_count: int
    details: dict[str, object]


class TrainingJobProgressRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step: str = Field(min_length=1)
    details: dict[str, object] = Field(default_factory=dict)


class TrainingJobFailureRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    error_message: str = Field(min_length=1)
