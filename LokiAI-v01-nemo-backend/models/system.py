"""Pydantic models for system commands and metrics."""
from pydantic import BaseModel
from typing import Dict


class SystemStatus(BaseModel):
    """System status metrics."""
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    services: Dict[str, bool]


class GPUInfo(BaseModel):
    """GPU information from nvidia-smi."""
    index: int
    name: str
    memory_total_mb: int
    memory_used_mb: int
    memory_free_mb: int
    utilization_percent: int
    temperature_c: int


class ModelInfo(BaseModel):
    """Model file information."""
    name: str
    path: str
    size_bytes: int
    model_type: str


class VersionInfo(BaseModel):
    """Framework version information."""
    nemo_version: str
    pytorch_version: str
    cuda_version: str
    python_version: str
