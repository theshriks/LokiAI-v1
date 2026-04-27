"""Checkpoint management API endpoints."""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from typing import List, Dict, Any
from pathlib import Path
import asyncio
import json
import uuid

from models.checkpoint import CheckpointMetadata, DownloadProgress, CheckpointComparison
from services.checkpoint_manager import CheckpointManager
from exceptions import FilesystemError, AuthenticationError, NetworkError
from config import settings

router = APIRouter(prefix="/api/checkpoints", tags=["checkpoints"])

# Initialize checkpoint manager
checkpoint_manager = CheckpointManager(checkpoint_dir=settings.checkpoint_dir)

# Store download progress by job_id
download_jobs: Dict[str, Dict[str, Any]] = {}


@router.get("", response_model=List[CheckpointMetadata])
async def get_checkpoints():
    """
    Scan filesystem and return all checkpoint files.
    
    Returns:
        List of CheckpointMetadata objects for all .nemo and .ckpt files
        
    Raises:
        HTTPException: If filesystem scan fails
    """
    try:
        checkpoints = checkpoint_manager.scan_checkpoints()
        return checkpoints
    except FilesystemError as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{checkpoint_id}")
async def delete_checkpoint(checkpoint_id: str):
    """
    Delete checkpoint file from filesystem.
    
    Args:
        checkpoint_id: MD5 hash of the checkpoint file path
        
    Returns:
        Success message with deleted checkpoint info
        
    Raises:
        HTTPException: If checkpoint not found or deletion fails
    """
    try:
        # First, scan to find the checkpoint with this ID
        checkpoints = checkpoint_manager.scan_checkpoints()
        checkpoint = next((cp for cp in checkpoints if cp.id == checkpoint_id), None)
        
        if not checkpoint:
            raise HTTPException(status_code=404, detail=f"Checkpoint with ID {checkpoint_id} not found")
        
        # Delete the checkpoint
        checkpoint_manager.delete_checkpoint(checkpoint.path)
        
        return {
            "success": True,
            "message": f"Checkpoint {checkpoint.name} deleted successfully",
            "checkpoint": checkpoint
        }
    except FilesystemError as e:
        raise HTTPException(status_code=500, detail=str(e))


def _run_download_task(job_id: str, model_id: str, api_key: str):
    """Background task to download model from NGC."""
    try:
        # Update status
        download_jobs[job_id]["status"] = "connecting"
        download_jobs[job_id]["message"] = "Connecting to NGC..."
        
        def progress_callback(progress: DownloadProgress):
            """Update progress in the jobs dict."""
            download_jobs[job_id]["progress"] = progress.percentage
            download_jobs[job_id]["bytes_downloaded"] = progress.bytes_downloaded
            download_jobs[job_id]["total_bytes"] = progress.total_bytes
            
            # Update message based on progress
            if progress.percentage < 1:
                download_jobs[job_id]["message"] = "Getting file list..."
            elif progress.percentage < 100:
                download_jobs[job_id]["message"] = f"Downloading {model_id}... {progress.percentage:.1f}%"
            else:
                download_jobs[job_id]["message"] = "Finalizing download..."
        
        # Update status
        download_jobs[job_id]["status"] = "downloading"
        download_jobs[job_id]["message"] = "Getting file list..."
        
        # Perform the download
        checkpoint_path = checkpoint_manager.download_from_ngc(
            model_id=model_id,
            api_key=api_key,
            progress_callback=progress_callback
        )
        
        # Success
        download_jobs[job_id]["status"] = "completed"
        download_jobs[job_id]["progress"] = 100
        download_jobs[job_id]["message"] = f"Download complete: {checkpoint_path.name}"
        download_jobs[job_id]["filename"] = checkpoint_path.name
        download_jobs[job_id]["checkpoint_path"] = str(checkpoint_path)
        
    except AuthenticationError as e:
        download_jobs[job_id]["status"] = "failed"
        download_jobs[job_id]["error"] = f"Authentication failed: {str(e)}"
        download_jobs[job_id]["message"] = "Authentication failed - check your NGC API key"
    except NetworkError as e:
        error_msg = str(e)
        download_jobs[job_id]["status"] = "failed"
        download_jobs[job_id]["error"] = error_msg
        # Provide helpful message based on error
        if "Invalid target" in error_msg or "no org specified" in error_msg:
            download_jobs[job_id]["message"] = "Invalid model ID format. Use: org/team/model_name"
        elif "not found" in error_msg.lower():
            download_jobs[job_id]["message"] = "Model not found on NGC"
        else:
            download_jobs[job_id]["message"] = "Network error during download"
    except FilesystemError as e:
        download_jobs[job_id]["status"] = "failed"
        download_jobs[job_id]["error"] = str(e)
        download_jobs[job_id]["message"] = "Failed to save downloaded file"
    except Exception as e:
        download_jobs[job_id]["status"] = "failed"
        download_jobs[job_id]["error"] = f"Unexpected error: {str(e)}"
        download_jobs[job_id]["message"] = "Download failed unexpectedly"


@router.post("/download")
async def download_checkpoint(model_id: str, ngc_api_key: str = None, background_tasks: BackgroundTasks = None):
    """
    Start NGC model download as a background task.
    
    Args:
        model_id: NGC model identifier (e.g., "nvidia/nemo/model_name")
        ngc_api_key: Optional NGC API key (uses settings if not provided)
        background_tasks: FastAPI background tasks
        
    Returns:
        Job ID for tracking download progress
    """
    # Use provided API key or fall back to settings
    api_key = ngc_api_key or settings.ngc_api_key
    
    if not api_key:
        raise HTTPException(
            status_code=400,
            detail="NGC API key is required. Please configure it in Settings."
        )
    
    # Generate job ID
    job_id = str(uuid.uuid4())
    
    # Initialize job status
    download_jobs[job_id] = {
        "job_id": job_id,
        "model_id": model_id,
        "status": "queued",
        "progress": 0,
        "message": "Download queued",
        "bytes_downloaded": 0,
        "total_bytes": 0,
        "error": None,
        "filename": None,
        "checkpoint_path": None
    }
    
    # Start download in background
    background_tasks.add_task(_run_download_task, job_id, model_id, api_key)
    
    return {
        "status": "started",
        "job_id": job_id,
        "message": "Download started in background"
    }


@router.get("/download/{job_id}/progress")
async def get_download_progress(job_id: str):
    """
    Get progress of a download job.
    
    Args:
        job_id: Job ID returned from download endpoint
        
    Returns:
        Progress information including status, percentage, and messages
    """
    if job_id not in download_jobs:
        raise HTTPException(status_code=404, detail=f"Download job {job_id} not found")
    
    job = download_jobs[job_id]
    
    return {
        "job_id": job_id,
        "status": job["status"],
        "progress": job["progress"],
        "message": job["message"],
        "bytes_downloaded": job["bytes_downloaded"],
        "total_bytes": job["total_bytes"],
        "error": job["error"],
        "filename": job["filename"],
        "checkpoint_path": job["checkpoint_path"]
    }


@router.delete("/download/{job_id}")
async def cleanup_download_job(job_id: str):
    """
    Clean up a completed download job from memory.
    
    Args:
        job_id: Job ID to clean up
        
    Returns:
        Success message
    """
    if job_id in download_jobs:
        del download_jobs[job_id]
        return {"success": True, "message": "Job cleaned up"}
    
    raise HTTPException(status_code=404, detail=f"Download job {job_id} not found")



@router.post("/compare", response_model=CheckpointComparison)
async def compare_checkpoints(checkpoint1_path: str, checkpoint2_path: str):
    """
    Compare two checkpoint files.
    
    Args:
        checkpoint1_path: Path to first checkpoint file
        checkpoint2_path: Path to second checkpoint file
        
    Returns:
        CheckpointComparison with architecture, hyperparameters, and metrics diffs
        
    Raises:
        HTTPException: If checkpoints cannot be loaded or compared
    """
    try:
        path1 = Path(checkpoint1_path)
        path2 = Path(checkpoint2_path)
        
        comparison = checkpoint_manager.compare_checkpoints(path1, path2)
        return comparison
        
    except FilesystemError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to compare checkpoints: {str(e)}")
