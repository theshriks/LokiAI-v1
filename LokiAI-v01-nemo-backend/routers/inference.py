from fastapi import APIRouter, HTTPException, UploadFile, File, Form, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from typing import Optional
import io

from schemas.inference import (
    ASRInferenceRequest,
    ASRInferenceResponse,
    TTSInferenceRequest,
    EvaluateRequest,
    ExportRequest,
    ExportResponse
)
from services.inference_service import (
    transcribe_audio,
    synthesize_speech,
    start_evaluation,
    get_eval_job,
    add_eval_subscriber,
    remove_eval_subscriber
)
from services.export_service import (
    start_export,
    get_export_job,
    add_export_subscriber,
    remove_export_subscriber
)

router = APIRouter(prefix="/api/inference", tags=["inference"])

@router.post("/asr", response_model=ASRInferenceResponse)
async def transcribe_audio_endpoint(
    audio_file: UploadFile = File(...),
    model_id: str = Form(...),
    beam_width: int = Form(1),
    language: str = Form("en"),
    punctuation: bool = Form(True),
    timestamps: bool = Form(False)
):
    """Transcribe audio using ASR model"""
    try:
        # Read audio file
        audio_content = await audio_file.read()
        
        # Transcribe
        result = await transcribe_audio(
            audio_content=audio_content,
            model_id=model_id,
            beam_width=beam_width,
            language=language,
            punctuation=punctuation,
            timestamps=timestamps
        )
        
        return result
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")

@router.post("/tts")
async def synthesize_speech_endpoint(request: TTSInferenceRequest):
    """Synthesize speech using TTS model"""
    try:
        # Synthesize
        wav_bytes = await synthesize_speech(
            text=request.text,
            model_id=request.model_id,
            speed=request.speed,
            pitch=request.pitch
        )
        
        # Return as streaming response
        return StreamingResponse(
            io.BytesIO(wav_bytes),
            media_type="audio/wav",
            headers={
                "Content-Disposition": "attachment; filename=synthesis.wav"
            }
        )
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Synthesis failed: {str(e)}")

@router.post("/evaluate")
async def start_evaluation_endpoint(request: EvaluateRequest):
    """Start model evaluation job"""
    try:
        job_id = await start_evaluation(
            model_id=request.model_id,
            manifest_path=request.manifest_path,
            beam_width=request.beam_width,
            batch_size=request.batch_size
        )
        
        return {"job_id": job_id, "status": "pending"}
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start evaluation: {str(e)}")

@router.get("/evaluate/{job_id}")
async def get_evaluation_status(job_id: str):
    """Get evaluation job status"""
    job = get_eval_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Evaluation job not found")
    
    return job

@router.websocket("/ws/evaluate/{job_id}/progress")
async def evaluation_progress_websocket(websocket: WebSocket, job_id: str):
    """WebSocket endpoint for evaluation progress"""
    await websocket.accept()
    
    # Verify job exists
    job = get_eval_job(job_id)
    if not job:
        await websocket.close(code=4004, reason="Evaluation job not found")
        return
    
    try:
        # Add subscriber
        add_eval_subscriber(job_id, websocket)
        
        # Keep connection alive
        while True:
            try:
                data = await websocket.receive_text()
                await websocket.send_text(data)  # Echo for ping/pong
            except WebSocketDisconnect:
                break
                
    except WebSocketDisconnect:
        pass
    finally:
        remove_eval_subscriber(job_id, websocket)

@router.post("/export")
async def start_export_endpoint(request: ExportRequest):
    """Start model export job"""
    try:
        job_id = await start_export(
            model_id=request.model_id,
            format=request.format,
            quantization=request.quantization,
            output_path=request.output_path
        )
        
        return {"job_id": job_id, "status": "pending"}
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start export: {str(e)}")

@router.get("/export/{job_id}", response_model=ExportResponse)
async def get_export_status(job_id: str):
    """Get export job status"""
    job = get_export_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Export job not found")
    
    return ExportResponse(
        job_id=job_id,
        status=job["status"],
        output_path=job.get("output_path"),
        file_size_bytes=job.get("file_size_bytes"),
        error=job.get("error")
    )

@router.websocket("/ws/export/{job_id}/progress")
async def export_progress_websocket(websocket: WebSocket, job_id: str):
    """WebSocket endpoint for export progress"""
    await websocket.accept()
    
    # Verify job exists
    job = get_export_job(job_id)
    if not job:
        await websocket.close(code=4004, reason="Export job not found")
        return
    
    try:
        # Add subscriber
        add_export_subscriber(job_id, websocket)
        
        # Keep connection alive
        while True:
            try:
                data = await websocket.receive_text()
                await websocket.send_text(data)  # Echo for ping/pong
            except WebSocketDisconnect:
                break
                
    except WebSocketDisconnect:
        pass
    finally:
        remove_export_subscriber(job_id, websocket)