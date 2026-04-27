from pydantic import BaseModel, Field
from typing import Optional, Literal, List, Any

class ASRInferenceRequest(BaseModel):
    model_id: str
    beam_width: int = Field(1, ge=1, le=10)
    language: str = "en"
    punctuation: bool = True
    timestamps: bool = False

class ASRInferenceResponse(BaseModel):
    transcript: str
    rtfx: Optional[float] = None
    latency_ms: float
    audio_duration_s: float
    model_id: str
    timestamps: Optional[Any] = None

class TTSInferenceRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1000)
    model_id: str
    speed: float = Field(1.0, ge=0.5, le=2.0)
    pitch: float = Field(1.0, ge=0.5, le=2.0)

class StreamingMessage(BaseModel):
    type: Literal["partial", "final", "error"]
    text: Optional[str] = None
    is_final: bool = False
    error: Optional[str] = None

class EvaluateRequest(BaseModel):
    model_id: str
    manifest_path: str
    beam_width: int = Field(1, ge=1, le=10)
    batch_size: int = Field(16, ge=1, le=128)

class EvaluateProgress(BaseModel):
    processed: int
    total: int
    current_wer: float
    current_cer: float
    elapsed_time_s: float

class EvaluateResult(BaseModel):
    job_id: str
    model_id: str
    manifest_path: str
    wer: float
    cer: float
    rtfx: float
    p50_latency_ms: float
    p99_latency_ms: float
    samples_evaluated: int
    total_duration_s: float
    completed_at: str

class ExportRequest(BaseModel):
    model_id: str
    format: Literal["nemo", "onnx", "tensorrt", "riva", "hf"]
    quantization: Literal["none", "int8", "fp8", "awq"] = "none"
    output_path: str

class ExportResponse(BaseModel):
    job_id: str
    status: Literal["pending", "exporting", "completed", "failed"]
    output_path: Optional[str] = None
    file_size_bytes: Optional[int] = None
    error: Optional[str] = None