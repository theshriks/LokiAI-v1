from pydantic import BaseModel, Field, validator
from typing import Literal, Optional, Dict, Any
from datetime import datetime

class TrainingRunRequest(BaseModel):
    run_name: str = Field(..., min_length=1, max_length=64)
    base_model: str = Field(..., min_length=1)
    task: Literal["sft", "lora", "pretrain", "adapter", "p_tuning"] = "sft"
    gpus: Literal[1, 2, 4, 8] = 1
    max_epochs: int = Field(..., ge=1, le=1000)
    batch_size: int = Field(..., ge=1)
    learning_rate: float = Field(..., ge=1e-8, le=1e-1)
    lr_scheduler: str = "cosine"
    dataset_train_manifest: str = Field(..., min_length=1)
    dataset_val_manifest: str = Field(..., min_length=1)
    parallelism: Literal["ddp", "tp", "pp", "fsdp"] = "ddp"
    precision: Literal["bf16", "fp16", "fp8"] = "bf16"
    lora_rank: Optional[int] = Field(None, ge=1, le=256)
    lora_alpha: Optional[int] = Field(None, ge=1, le=512)
    checkpoint_every_n_steps: Optional[int] = Field(None, ge=1)
    save_top_k: Optional[int] = Field(5, ge=1)
    monitor_metric: Optional[str] = "val_wer"

    @validator('run_name')
    def validate_run_name(cls, v):
        import re
        if not re.match(r'^[a-z0-9][a-z0-9-]*$', v):
            raise ValueError('Run name must contain only lowercase letters, numbers, and hyphens. Must start with letter/number.')
        return v

    @validator('batch_size')
    def validate_batch_size(cls, v):
        # Check if power of 2
        if v <= 0 or (v & (v - 1)) != 0:
            raise ValueError('Batch size must be a power of 2 (1, 2, 4, 8, 16, 32, 64, 128)')
        return v

    @validator('lora_rank')
    def validate_lora_rank(cls, v, values):
        if values.get('task') == 'lora' and v is None:
            raise ValueError('LoRA rank is required when task is LoRA')
        return v

class TrainingRunResponse(BaseModel):
    run_id: str
    pid: Optional[int]
    status: Literal["queued", "running", "done", "failed", "stopped"]

class TrainingRunStatus(BaseModel):
    run_id: str
    run_name: str
    status: Literal["queued", "running", "done", "failed", "stopped"]
    pid: Optional[int]
    metrics: Dict[str, Any] = {}
    start_time: datetime
    end_time: Optional[datetime] = None
    error_message: Optional[str] = None

class ManifestValidationRequest(BaseModel):
    path: str

class ManifestValidation(BaseModel):
    valid: bool
    error: Optional[str] = None
    sample_count: Optional[int] = None
    sample_duration_total_hours: Optional[float] = None

class LogMessage(BaseModel):
    type: Literal["log", "metrics", "complete"]
    line: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
    return_code: Optional[int] = None