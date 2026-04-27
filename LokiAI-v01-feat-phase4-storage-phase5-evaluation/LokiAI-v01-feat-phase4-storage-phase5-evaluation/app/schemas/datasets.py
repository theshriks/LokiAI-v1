from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class DatasetResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    file_path: str
    size_bytes: int
    format: str
    project_id: str
    uploaded_by: str
    uploaded_at: str
    status: str
