import uuid
import asyncio
import time
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime

from schemas.inference import ExportResponse
from services.model_registry import get_model_info
from config import settings

# Global storage for export jobs
_export_jobs: Dict[str, Dict[str, Any]] = {}
_export_subscribers: Dict[str, List] = {}

async def start_export(
    model_id: str,
    format: str,
    quantization: str = "none",
    output_path: str = None
) -> str:
    """
    Start a model export job.
    Returns job_id for progress tracking.
    """
    job_id = str(uuid.uuid4())
    
    # Verify model is loaded
    model_info = get_model_info(model_id)
    if not model_info:
        raise ValueError(f"Model '{model_id}' is not loaded")
    
    # Generate output path if not provided
    if not output_path:
        export_dir = Path(settings.export_dir)
        export_dir.mkdir(parents=True, exist_ok=True)
        
        model_name = model_id.replace('/', '_').replace('\\', '_')
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if format == "nemo":
            output_path = str(export_dir / f"{model_name}_{timestamp}.nemo")
        elif format == "onnx":
            output_path = str(export_dir / f"{model_name}_{timestamp}.onnx")
        elif format == "tensorrt":
            output_path = str(export_dir / f"{model_name}_{timestamp}.trt")
        elif format == "riva":
            output_path = str(export_dir / f"{model_name}_{timestamp}.riva")
        elif format == "hf":
            output_path = str(export_dir / f"{model_name}_{timestamp}_hf")
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    # Initialize job
    _export_jobs[job_id] = {
        "status": "pending",
        "model_id": model_id,
        "format": format,
        "quantization": quantization,
        "output_path": output_path,
        "started_at": datetime.now()
    }
    _export_subscribers[job_id] = []
    
    # Start background task
    asyncio.create_task(_run_export(job_id))
    
    return job_id

async def _run_export(job_id: str):
    """
    Background task to run model export.
    """
    job = _export_jobs[job_id]
    job["status"] = "exporting"
    
    try:
        model_id = job["model_id"]
        format = job["format"]
        output_path = job["output_path"]
        
        # Broadcast start
        await _broadcast_export_log(job_id, f"Starting export of {model_id} to {format}...")
        
        # In production, this would use real NeMo export:
        # if format == "nemo":
        #     model.save_to(output_path)
        # elif format == "onnx":
        #     model.export(output_path)
        # etc.
        
        # Mock export process
        await asyncio.sleep(2)  # Simulate export time
        await _broadcast_export_log(job_id, "Converting model architecture...")
        
        await asyncio.sleep(2)
        await _broadcast_export_log(job_id, "Optimizing weights...")
        
        await asyncio.sleep(1)
        await _broadcast_export_log(job_id, "Writing output file...")
        
        # Create a mock output file
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Write mock file
        with open(output_file, 'wb') as f:
            f.write(b'MOCK_EXPORT_FILE' * 1000)  # Mock file content
        
        file_size = output_file.stat().st_size
        
        await _broadcast_export_log(job_id, f"Export complete! File size: {file_size / (1024*1024):.2f} MB")
        
        job["status"] = "completed"
        job["output_path"] = str(output_file)
        job["file_size_bytes"] = file_size
        job["completed_at"] = datetime.now()
        
        await _broadcast_export_complete(job_id, str(output_file), file_size)
        
    except Exception as e:
        job["status"] = "failed"
        job["error"] = str(e)
        await _broadcast_export_error(job_id, str(e))

async def _broadcast_export_log(job_id: str, message: str):
    """Broadcast log message to WebSocket subscribers"""
    if job_id not in _export_subscribers:
        return
    
    msg = {"type": "log", "message": message}
    
    active_subscribers = []
    for ws in _export_subscribers[job_id]:
        try:
            import json
            await ws.send_text(json.dumps(msg))
            active_subscribers.append(ws)
        except:
            pass
    
    _export_subscribers[job_id] = active_subscribers

async def _broadcast_export_complete(job_id: str, output_path: str, file_size: int):
    """Broadcast completion to WebSocket subscribers"""
    if job_id not in _export_subscribers:
        return
    
    msg = {
        "type": "complete",
        "output_path": output_path,
        "file_size_bytes": file_size
    }
    
    for ws in _export_subscribers[job_id]:
        try:
            import json
            await ws.send_text(json.dumps(msg))
        except:
            pass
    
    _export_subscribers[job_id] = []

async def _broadcast_export_error(job_id: str, error: str):
    """Broadcast error to WebSocket subscribers"""
    if job_id not in _export_subscribers:
        return
    
    msg = {"type": "error", "error": error}
    
    for ws in _export_subscribers[job_id]:
        try:
            import json
            await ws.send_text(json.dumps(msg))
        except:
            pass
    
    _export_subscribers[job_id] = []

def get_export_job(job_id: str) -> Optional[Dict[str, Any]]:
    """Get export job status"""
    return _export_jobs.get(job_id)

def add_export_subscriber(job_id: str, websocket):
    """Add WebSocket subscriber for export progress"""
    if job_id not in _export_subscribers:
        _export_subscribers[job_id] = []
    _export_subscribers[job_id].append(websocket)

def remove_export_subscriber(job_id: str, websocket):
    """Remove WebSocket subscriber"""
    if job_id in _export_subscribers:
        try:
            _export_subscribers[job_id].remove(websocket)
        except ValueError:
            pass