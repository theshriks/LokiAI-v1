"""Pydantic models for job execution."""
from pydantic import BaseModel
from typing import Dict, Any, List, Optional


class CuratorJobParams(BaseModel):
    """Parameters for NeMo Curator job execution."""
    input_path: str
    output_path: str
    config: Dict[str, Any]


class DataDesignerJobParams(BaseModel):
    """Parameters for DataDesigner job execution."""
    input_path: str
    output_path: str
    config: Dict[str, Any]


class JobResult(BaseModel):
    """Result of job execution."""
    job_id: str
    status: str  # "success", "failed", "cancelled"
    exit_code: int
    output_files: List[str]
    error_message: Optional[str] = None
