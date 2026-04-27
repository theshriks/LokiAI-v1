"""System command API endpoints."""
from fastapi import APIRouter, HTTPException
from typing import List

from models.system import SystemStatus, GPUInfo, ModelInfo, VersionInfo
from services.system_command_service import SystemCommandService
from exceptions import SystemCommandError
from config import settings

router = APIRouter(prefix="/api/system", tags=["system"])

# Initialize system command service
system_service = SystemCommandService(checkpoint_dir=settings.checkpoint_dir)


@router.post("/status", response_model=SystemStatus)
async def get_system_status():
    """
    Get system status including CPU, memory, disk usage and service status.
    
    Returns:
        SystemStatus with all system metrics
        
    Raises:
        HTTPException: If unable to gather system metrics
    """
    try:
        status = system_service.get_status()
        return status
    except SystemCommandError as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/gpu", response_model=List[GPUInfo])
async def get_gpu_info():
    """
    Get GPU information using pynvml with nvidia-smi fallback.
    
    Returns:
        List of GPUInfo objects with GPU details (empty list if no GPUs)
        
    Raises:
        HTTPException: If unable to gather GPU information
    """
    try:
        gpu_info = system_service.get_gpu_info()
        return gpu_info
    except SystemCommandError as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/list-models", response_model=List[ModelInfo])
async def list_models():
    """
    List available models by scanning the checkpoint directory.
    
    Returns:
        List of ModelInfo objects with model details
        
    Raises:
        HTTPException: If unable to scan checkpoint directory
    """
    try:
        models = system_service.list_models()
        return models
    except SystemCommandError as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/version", response_model=VersionInfo)
async def get_version_info():
    """
    Get version information for NeMo, PyTorch, and CUDA.
    
    Returns cached version info since versions are immutable during runtime.
    
    Returns:
        VersionInfo with all version strings
        
    Raises:
        HTTPException: If unable to determine version information
    """
    try:
        version_info = system_service.get_version_info()
        return version_info
    except SystemCommandError as e:
        raise HTTPException(status_code=500, detail=str(e))
