"""Pydantic models for log parsing."""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Dict


class LogEntry(BaseModel):
    """Parsed log entry from NeMo training logs."""
    timestamp: datetime
    level: str
    message: str
    metrics: Optional[Dict[str, float]] = None
