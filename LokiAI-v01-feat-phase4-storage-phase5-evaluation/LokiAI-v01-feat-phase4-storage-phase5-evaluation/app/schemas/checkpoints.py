from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class CheckpointResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    model_id: str | None = None
    training_job_id: str | None = None
    file_path: str
    size_bytes: int
    step: int | None = None
    loss: float | None = None
    created_at: str
    created_by: str


class CheckpointUploadRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    project_id: str = Field(min_length=1)
    training_job_id: str | None = None
    model_id: str | None = None
    step: int | None = Field(default=None, ge=0)
    loss: float | None = None
