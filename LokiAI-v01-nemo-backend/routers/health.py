from fastapi import APIRouter
import sys
import torch
import subprocess
from pathlib import Path
from typing import Dict
from pydantic import BaseModel
from config import settings

# Import nemo after adding to path
try:
    import nemo
except ImportError:
    # Fallback for development
    nemo = None

router = APIRouter()


class HealthResponse(BaseModel):
    """Health check response model."""
    status: str
    checks: Dict[str, bool]
    nemo_version: str = None
    torch_version: str = None
    cuda_available: bool = False
    cuda_version: str = None
    gpu_count: int = 0
    python_version: str = None
    driver_version: str = None
    dev_mode: bool = False


@router.get("/health", response_model=HealthResponse)
async def get_health():
    """
    Get system health status with real NeMo and hardware information.
    
    Verifies:
    - Filesystem access to critical directories (checkpoints, logs)
    - PyTorch availability
    - CUDA availability (if applicable)
    - NeMo framework availability
    
    Returns:
        HealthResponse with status and detailed checks
    """
    checks = {}
    
    # Check filesystem access to critical directories
    checkpoint_dir = Path(settings.checkpoint_dir)
    log_dir = Path("/logs")
    
    try:
        checkpoint_dir.mkdir(parents=True, exist_ok=True)
        # Try to write a test file
        test_file = checkpoint_dir / ".health_check"
        test_file.write_text("health check")
        test_file.unlink()
        checks["checkpoint_dir_accessible"] = True
    except Exception:
        checks["checkpoint_dir_accessible"] = False
    
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        # Try to write a test file
        test_file = log_dir / ".health_check"
        test_file.write_text("health check")
        test_file.unlink()
        checks["log_dir_accessible"] = True
    except Exception:
        checks["log_dir_accessible"] = False
    
    # Check PyTorch availability
    checks["pytorch_available"] = True  # Already imported
    
    # Check CUDA availability
    cuda_available = torch.cuda.is_available()
    checks["cuda_available"] = cuda_available
    gpu_count = torch.cuda.device_count() if cuda_available else 0
    cuda_version = torch.version.cuda if cuda_available else None

    # Check NeMo availability
    checks["nemo_available"] = nemo is not None

    # Get GPU driver version via nvidia-smi subprocess
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=5
        )
        driver_version = result.stdout.strip().split("\n")[0] if result.returncode == 0 else None
    except (FileNotFoundError, subprocess.TimeoutExpired):
        driver_version = None

    # Determine overall status
    critical_checks = ["checkpoint_dir_accessible", "log_dir_accessible", "pytorch_available"]
    status = "healthy" if all(checks.get(check, False) for check in critical_checks) else "unhealthy"

    return HealthResponse(
        status=status,
        checks=checks,
        nemo_version=nemo.__version__ if nemo else "Not Available",
        torch_version=torch.__version__,
        cuda_available=cuda_available,
        cuda_version=cuda_version,
        gpu_count=gpu_count,
        python_version=sys.version.split(" ")[0],
        driver_version=driver_version,
        dev_mode=settings.dev_mode if hasattr(settings, 'dev_mode') else False,
    )