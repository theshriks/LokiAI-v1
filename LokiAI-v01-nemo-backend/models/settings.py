"""Pydantic models for settings management."""
from pydantic import BaseModel, Field
from typing import Optional


class Settings(BaseModel):
    """Application settings persisted in .env file."""
    ngc_api_key: Optional[str] = None
    huggingface_token: Optional[str] = None
    wandb_api_key: Optional[str] = None
    checkpoint_dir: str = "/checkpoints"
    log_dir: str = "/logs"
    enable_gpu: bool = True
    max_concurrent_jobs: int = 2


class PathValidation(BaseModel):
    """Result of filesystem path validation."""
    path: str
    exists: bool
    readable: bool
    writable: bool
    can_create: bool
    error_message: Optional[str] = None


class VerificationResult(BaseModel):
    """Result of API key verification."""
    service: str
    valid: bool
    username: Optional[str] = None
    error_message: Optional[str] = None
