from pydantic import BaseModel
from typing import Optional


class HealthResponse(BaseModel):
    status: str
    nemo_version: str
    torch_version: str
    cuda_available: bool
    cuda_version: Optional[str]
    gpu_count: int
    python_version: str
    driver_version: Optional[str]
    dev_mode: bool