"""Pydantic models for checkpoint management."""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Dict, Any


class CheckpointMetadata(BaseModel):
    """Metadata for a model checkpoint file."""
    id: str = Field(description="Unique identifier (filename hash)")
    name: str = Field(description="Checkpoint filename")
    path: str = Field(description="Full filesystem path")
    size_bytes: int = Field(description="File size in bytes")
    modified_at: datetime = Field(description="Last modification timestamp")
    file_type: str = Field(description="Extension: .nemo or .ckpt")


class DownloadProgress(BaseModel):
    """Progress information for NGC model downloads."""
    bytes_downloaded: int
    total_bytes: int
    percentage: float
    speed_mbps: float


class CheckpointComparison(BaseModel):
    """Comparison result for two checkpoint files."""
    checkpoint1: CheckpointMetadata
    checkpoint2: CheckpointMetadata
    architecture_diff: Dict[str, Any]
    hyperparameters_diff: Dict[str, Any]
    metrics_diff: Optional[Dict[str, Any]] = None
