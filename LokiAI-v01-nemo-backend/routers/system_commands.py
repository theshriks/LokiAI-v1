"""System command API endpoints."""
from fastapi import APIRouter, HTTPException
from services.system_command_service import SystemCommandService
from models.system import SystemStatus, GPUInfo, ModelInfo, VersionInfo
from exceptions import SystemCommandError
from config import settings
from typing import List

router = APIRouter()

# Initialize the system command service
system_service = SystemCommandService(checkpoint_dir=settings.checkpoint_dir)


@router.post("/api/system/status", response_model=SystemStatus)
async def get_system_status():
    """Get system status including CPU, memory, disk usage and service status.
    
    Returns:
        SystemStatus: System metrics and service status
        
    Raises:
        HTTPException: If unable to gather system metrics
    """
    try:
        return system_service.get_status()
    except SystemCommandError as e:
        raise HTTPException(status_code=500, detail=e.message)


@router.post("/api/system/gpu", response_model=List[GPUInfo])
async def get_gpu_info():
    """Get GPU information using pynvml with nvidia-smi fallback.
    
    Returns:
        List[GPUInfo]: List of GPU information objects
        
    Raises:
        HTTPException: If unable to gather GPU information
    """
    try:
        return system_service.get_gpu_info()
    except SystemCommandError as e:
        raise HTTPException(status_code=500, detail=e.message)


@router.post("/api/system/list-models", response_model=List[ModelInfo])
async def list_models():
    """List available models by scanning the checkpoint directory.
    
    Returns:
        List[ModelInfo]: List of available model information
        
    Raises:
        HTTPException: If unable to scan checkpoint directory
    """
    try:
        return system_service.list_models()
    except SystemCommandError as e:
        raise HTTPException(status_code=500, detail=e.message)


@router.post("/api/system/version", response_model=VersionInfo)
async def get_version_info():
    """Get version information for NeMo, PyTorch, and CUDA.
    
    Returns cached version info since versions are immutable during runtime.
    
    Returns:
        VersionInfo: Framework version information
        
    Raises:
        HTTPException: If unable to determine version information
    """
    try:
        return system_service.get_version_info()
    except SystemCommandError as e:
        raise HTTPException(status_code=500, detail=e.message)