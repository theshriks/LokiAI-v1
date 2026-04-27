from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from typing import List
import json

from schemas.training import (
    TrainingRunRequest, 
    TrainingRunResponse, 
    TrainingRunStatus,
    ManifestValidationRequest,
    ManifestValidation,
    LogMessage
)
from services.nemo_runner import (
    start_run,
    stop_run,
    get_run,
    get_all_runs,
    add_log_subscriber,
    remove_log_subscriber
)
from services.manifest_validator import validate_manifest

router = APIRouter(prefix="/api/training", tags=["training"])

@router.post("/start", response_model=TrainingRunResponse)
async def start_training_run(request: TrainingRunRequest):
    """Start a new training run"""
    try:
        run = await start_run(request)
        return TrainingRunResponse(
            run_id=run.run_id,
            pid=run.pid,
            status=run.status
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start training: {str(e)}")

@router.get("/runs", response_model=List[TrainingRunStatus])
async def list_training_runs():
    """Get all training runs"""
    try:
        runs = get_all_runs()
        return [
            TrainingRunStatus(
                run_id=run.run_id,
                run_name=run.run_name,
                status=run.status,
                pid=run.pid,
                metrics=run.metrics,
                start_time=run.start_time,
                end_time=run.end_time,
                error_message=run.error_message
            )
            for run in runs
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get training runs: {str(e)}")

@router.get("/runs/{run_id}", response_model=TrainingRunStatus)
async def get_training_run(run_id: str):
    """Get a specific training run"""
    run = get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Training run not found")
    
    return TrainingRunStatus(
        run_id=run.run_id,
        run_name=run.run_name,
        status=run.status,
        pid=run.pid,
        metrics=run.metrics,
        start_time=run.start_time,
        end_time=run.end_time,
        error_message=run.error_message
    )

@router.delete("/runs/{run_id}")
async def stop_training_run(run_id: str):
    """Stop a training run"""
    success = stop_run(run_id)
    if not success:
        raise HTTPException(status_code=404, detail="Training run not found or already stopped")
    
    return {"status": "stopped"}

@router.post("/validate-manifest", response_model=ManifestValidation)
async def validate_training_manifest(request: ManifestValidationRequest):
    """Validate a training manifest file"""
    try:
        result = validate_manifest(request.path)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to validate manifest: {str(e)}")

@router.websocket("/ws/training/{run_id}/logs")
async def training_logs_websocket(websocket: WebSocket, run_id: str):
    """WebSocket endpoint for streaming training logs"""
    await websocket.accept()
    
    # Get the training run
    run = get_run(run_id)
    if not run:
        await websocket.close(code=4004, reason="Training run not found")
        return
    
    try:
        # Add subscriber
        add_log_subscriber(run_id, websocket)
        
        # Send existing log lines (catch-up)
        for line in run.log_buffer:
            message = LogMessage(type="log", line=line)
            await websocket.send_text(message.json())
        
        # Send current metrics
        if run.metrics:
            message = LogMessage(type="metrics", data=run.metrics)
            await websocket.send_text(message.json())
        
        # Keep connection alive
        while True:
            # Wait for client messages (ping/pong)
            try:
                data = await websocket.receive_text()
                # Echo back for ping/pong
                await websocket.send_text(data)
            except WebSocketDisconnect:
                break
                
    except WebSocketDisconnect:
        pass
    finally:
        # Remove subscriber
        remove_log_subscriber(run_id, websocket)