"""Job execution API endpoints with WebSocket support."""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException
from typing import Dict
import json
import asyncio

from models.jobs import CuratorJobParams, DataDesignerJobParams, JobResult
from services.job_execution_service import JobExecutionService
from exceptions import JobExecutionError

router = APIRouter(prefix="/api/jobs", tags=["jobs"])

# Initialize job execution service
job_service = JobExecutionService()

# Track active WebSocket connections
active_connections: Dict[str, WebSocket] = {}


@router.post("/curator")
async def start_curator_job(params: CuratorJobParams):
    """
    Start a NeMo Curator job (returns job_id for WebSocket connection).
    
    Args:
        params: CuratorJobParams with input_path, output_path, and config
        
    Returns:
        Job ID for connecting to WebSocket stream
        
    Note:
        Connect to /ws/jobs/{job_id} to receive real-time output
    """
    import uuid
    job_id = str(uuid.uuid4())
    
    return {
        "job_id": job_id,
        "message": "Job queued. Connect to WebSocket for output.",
        "websocket_url": f"/ws/jobs/{job_id}",
        "params": params.dict()
    }


@router.post("/datadesigner")
async def start_datadesigner_job(params: DataDesignerJobParams):
    """
    Start a DataDesigner job (returns job_id for WebSocket connection).
    
    Args:
        params: DataDesignerJobParams with input_path, output_path, and config
        
    Returns:
        Job ID for connecting to WebSocket stream
        
    Note:
        Connect to /ws/jobs/{job_id} to receive real-time output
    """
    import uuid
    job_id = str(uuid.uuid4())
    
    return {
        "job_id": job_id,
        "message": "Job queued. Connect to WebSocket for output.",
        "websocket_url": f"/ws/jobs/{job_id}",
        "params": params.dict()
    }


@router.websocket("/ws/jobs/{job_id}")
async def job_websocket(websocket: WebSocket, job_id: str):
    """
    WebSocket endpoint for streaming job output.
    
    Client should send a JSON message to start the job:
    {
        "action": "start",
        "job_type": "curator" | "datadesigner",
        "params": {
            "input_path": "...",
            "output_path": "...",
            "config": {...}
        }
    }
    
    Server will stream output lines as JSON messages:
    {
        "type": "output",
        "data": "log line..."
    }
    
    Final message will be:
    {
        "type": "complete",
        "result": {
            "job_id": "...",
            "status": "success" | "failed" | "cancelled",
            "exit_code": 0,
            "output_files": [...],
            "error_message": null
        }
    }
    """
    await websocket.accept()
    active_connections[job_id] = websocket
    
    try:
        # Wait for start command from client
        start_message = await websocket.receive_text()
        start_data = json.loads(start_message)
        
        if start_data.get("action") != "start":
            await websocket.send_json({
                "type": "error",
                "message": "First message must be {\"action\": \"start\", ...}"
            })
            await websocket.close()
            return
        
        job_type = start_data.get("job_type")
        params_data = start_data.get("params")
        
        if not job_type or not params_data:
            await websocket.send_json({
                "type": "error",
                "message": "Missing job_type or params in start message"
            })
            await websocket.close()
            return
        
        # Output callback to send lines to WebSocket
        async def output_callback(line: str):
            """Send output line to WebSocket."""
            try:
                await websocket.send_json({
                    "type": "output",
                    "data": line
                })
            except Exception:
                # WebSocket might be closed, ignore
                pass
        
        # Execute the job based on type
        try:
            if job_type == "curator":
                params = CuratorJobParams(**params_data)
                result = await job_service.execute_curator_job(params, output_callback)
            elif job_type == "datadesigner":
                params = DataDesignerJobParams(**params_data)
                result = await job_service.execute_datadesigner_job(params, output_callback)
            else:
                await websocket.send_json({
                    "type": "error",
                    "message": f"Unknown job type: {job_type}"
                })
                await websocket.close()
                return
            
            # Send completion message
            await websocket.send_json({
                "type": "complete",
                "result": result.dict()
            })
            
        except JobExecutionError as e:
            await websocket.send_json({
                "type": "error",
                "message": str(e),
                "details": e.details
            })
        except Exception as e:
            await websocket.send_json({
                "type": "error",
                "message": f"Unexpected error: {str(e)}"
            })
        
    except WebSocketDisconnect:
        # Client disconnected, cancel job if running
        await job_service.cancel_job(job_id)
    except Exception as e:
        try:
            await websocket.send_json({
                "type": "error",
                "message": f"WebSocket error: {str(e)}"
            })
        except:
            pass
    finally:
        # Clean up connection
        if job_id in active_connections:
            del active_connections[job_id]
        try:
            await websocket.close()
        except:
            pass


@router.delete("/jobs/{job_id}")
async def cancel_job(job_id: str):
    """
    Cancel a running job.
    
    Args:
        job_id: ID of the job to cancel
        
    Returns:
        Success message if job was cancelled
        
    Raises:
        HTTPException: If job not found
    """
    cancelled = await job_service.cancel_job(job_id)
    
    if not cancelled:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found or already completed")
    
    return {
        "success": True,
        "message": f"Job {job_id} cancelled successfully"
    }
