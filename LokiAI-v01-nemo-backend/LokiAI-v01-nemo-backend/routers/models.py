from fastapi import APIRouter, HTTPException
from typing import List
from schemas.models import ModelInfo, LoadedModel, LoadModelRequest, LoadJobStatus, UnloadResult
from services.model_registry import (
    get_available_models,
    load_model,
    get_load_job_status,
    get_loaded_models,
    unload_model,
    get_model_info
)

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("/available", response_model=List[ModelInfo])
async def list_available_models():
    """Get list of available models from NeMo registry"""
    try:
        return get_available_models()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get available models: {str(e)}")


@router.post("/load")
async def load_model_endpoint(request: LoadModelRequest):
    """Start loading a model in background"""
    try:
        job_id = await load_model(request)
        return {"job_id": job_id, "status": "pending"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start model loading: {str(e)}")


@router.get("/load/{job_id}", response_model=LoadJobStatus)
async def get_load_status(job_id: str):
    """Get status of a model loading job"""
    status = get_load_job_status(job_id)
    if not status:
        raise HTTPException(status_code=404, detail="Job not found")
    return status


@router.get("/loaded", response_model=List[LoadedModel])
async def list_loaded_models():
    """Get list of currently loaded models"""
    try:
        return get_loaded_models()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get loaded models: {str(e)}")


@router.delete("/{model_id}", response_model=UnloadResult)
async def unload_model_endpoint(model_id: str):
    """Unload a model and free GPU memory"""
    try:
        return unload_model(model_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to unload model: {str(e)}")


@router.get("/{model_id}/info", response_model=LoadedModel)
async def get_model_details(model_id: str):
    """Get detailed information about a loaded model"""
    model = get_model_info(model_id)
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")
    return model