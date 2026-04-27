from pydantic import BaseModel
from typing import Literal
from datetime import datetime

class ModelInfo(BaseModel):
    id: str
    name: str
    type: Literal["asr", "tts", "mm", "llm"]
    params: str
    source: Literal["ngc", "hf", "local"]
    description: str

class LoadedModel(BaseModel):
    id: str
    name: str
    type: str
    status: Literal["loading", "online", "standby", "failed"]
    vram_gb: float
    gpu_id: int
    loaded_at: datetime
    rtfx: float | None

class LoadModelRequest(BaseModel):
    model_id: str
    precision: Literal["bf16", "fp16", "fp8"] = "bf16"
    target_gpu: int | Literal["auto"] = "auto"
    source: Literal["ngc", "hf", "local"] = "ngc"
    local_path: str | None = None

class LoadJobStatus(BaseModel):
    job_id: str
    status: Literal["pending", "loading", "loaded", "failed"]
    progress_pct: int
    error: str | None = None

class UnloadResult(BaseModel):
    status: Literal["unloaded"]
    vram_freed_gb: float