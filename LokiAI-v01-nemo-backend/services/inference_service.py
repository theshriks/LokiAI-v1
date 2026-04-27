import time
import tempfile
import uuid
import json
import asyncio
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime

try:
    import soundfile as sf
    import numpy as np
    _soundfile_available = True
except ImportError:
    _soundfile_available = False

from schemas.inference import (
    ASRInferenceResponse,
    EvaluateProgress,
    EvaluateResult
)
from services.model_registry import get_model_info

# Global storage for evaluation jobs
_eval_jobs: Dict[str, Dict[str, Any]] = {}
_eval_subscribers: Dict[str, List] = {}

async def transcribe_audio(
    audio_content: bytes,
    model_id: str,
    beam_width: int = 1,
    language: str = "en",
    punctuation: bool = True,
    timestamps: bool = False,
) -> ASRInferenceResponse:
    """
    Transcribe audio using a loaded NeMo ASR model.
    """
    # Get model from registry
    model_info = get_model_info(model_id)
    if not model_info:
        raise ValueError(f"Model '{model_id}' is not loaded. Load it first.")
    
    # For now, return mock data since NeMo models aren't actually loaded
    # In production, this would use the real model
    
    # Save upload to temp file
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(audio_content)
        tmp_path = tmp.name
    
    try:
        # Get audio duration
        if _soundfile_available:
            audio_data, sample_rate = sf.read(tmp_path)
            audio_duration_s = len(audio_data) / sample_rate
        else:
            # Fallback: estimate from file size
            audio_duration_s = len(audio_content) / (16000 * 2)  # 16kHz, 16-bit
        
        # Simulate transcription timing
        t_start = time.perf_counter()
        
        # In production, this would be:
        # if timestamps:
        #     hypotheses = model.transcribe([tmp_path], return_hypotheses=True)
        #     transcript = hypotheses[0].text
        #     word_timestamps = hypotheses[0].timestep
        # else:
        #     transcriptions = model.transcribe([tmp_path])
        #     transcript = transcriptions[0]
        
        # Mock transcription
        await asyncio.sleep(0.1)  # Simulate processing time
        transcript = "This is a mock transcription. Real NeMo model integration required."
        
        t_end = time.perf_counter()
        inference_time_s = t_end - t_start
        
        rtfx = round(audio_duration_s / inference_time_s, 1) if inference_time_s > 0 else None
        
        return ASRInferenceResponse(
            transcript=transcript,
            rtfx=rtfx,
            latency_ms=round(inference_time_s * 1000, 1),
            audio_duration_s=round(audio_duration_s, 2),
            model_id=model_id,
            timestamps=None
        )
    finally:
        Path(tmp_path).unlink(missing_ok=True)

async def synthesize_speech(
    text: str,
    model_id: str,
    speed: float = 1.0,
    pitch: float = 1.0
) -> bytes:
    """
    Synthesize speech using a loaded NeMo TTS model.
    Returns WAV audio bytes.
    """
    # Get model from registry
    model_info = get_model_info(model_id)
    if not model_info:
        raise ValueError(f"Model '{model_id}' is not loaded. Load it first.")
    
    # In production, this would use the real TTS model:
    # spec_model.eval()
    # with torch.no_grad():
    #     parsed = spec_model.parse(text)
    #     spectrogram = spec_model.generate_spectrogram(tokens=parsed)
    #     audio = vocoder_model.convert_spectrogram_to_audio(spec=spectrogram)
    
    # Mock: Generate a simple sine wave as placeholder
    await asyncio.sleep(0.2)  # Simulate processing
    
    if _soundfile_available:
        # Generate 1 second of 440Hz sine wave
        sample_rate = 22050
        duration = 1.0
        t = np.linspace(0, duration, int(sample_rate * duration))
        audio = np.sin(2 * np.pi * 440 * t) * 0.3
        
        # Write to temp file and read back as bytes
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            sf.write(tmp.name, audio, sample_rate)
            tmp_path = tmp.name
        
        try:
            with open(tmp_path, 'rb') as f:
                wav_bytes = f.read()
            return wav_bytes
        finally:
            Path(tmp_path).unlink(missing_ok=True)
    else:
        # Return minimal WAV header + silence
        return b'RIFF' + b'\x00' * 100

async def start_evaluation(
    model_id: str,
    manifest_path: str,
    beam_width: int = 1,
    batch_size: int = 16
) -> str:
    """
    Start an evaluation job.
    Returns job_id for progress tracking.
    """
    job_id = str(uuid.uuid4())
    
    # Verify model is loaded
    model_info = get_model_info(model_id)
    if not model_info:
        raise ValueError(f"Model '{model_id}' is not loaded")
    
    # Verify manifest exists
    manifest_file = Path(manifest_path)
    if not manifest_file.exists():
        raise ValueError(f"Manifest file not found: {manifest_path}")
    
    # Initialize job
    _eval_jobs[job_id] = {
        "status": "pending",
        "model_id": model_id,
        "manifest_path": manifest_path,
        "beam_width": beam_width,
        "batch_size": batch_size,
        "started_at": datetime.now()
    }
    _eval_subscribers[job_id] = []
    
    # Start background task
    asyncio.create_task(_run_evaluation(job_id))
    
    return job_id

async def _run_evaluation(job_id: str):
    """
    Background task to run evaluation.
    """
    job = _eval_jobs[job_id]
    job["status"] = "running"
    
    try:
        manifest_path = job["manifest_path"]
        
        # Load manifest
        samples = []
        with open(manifest_path, 'r') as f:
            for line in f:
                if line.strip():
                    samples.append(json.loads(line))
        
        total_samples = len(samples)
        
        # Mock evaluation process
        latencies = []
        total_duration = 0.0
        
        for i, sample in enumerate(samples):
            # Simulate processing
            await asyncio.sleep(0.1)
            
            # Mock metrics
            latency_ms = 50 + (i % 100)
            latencies.append(latency_ms)
            total_duration += sample.get('duration', 3.0)
            
            # Update progress
            progress = EvaluateProgress(
                processed=i + 1,
                total=total_samples,
                current_wer=0.15 + (i * 0.001),  # Mock WER
                current_cer=0.08 + (i * 0.0005),  # Mock CER
                elapsed_time_s=(datetime.now() - job["started_at"]).total_seconds()
            )
            
            await _broadcast_eval_progress(job_id, progress)
        
        # Calculate final metrics
        latencies.sort()
        p50_latency = latencies[len(latencies) // 2]
        p99_latency = latencies[int(len(latencies) * 0.99)]
        
        result = EvaluateResult(
            job_id=job_id,
            model_id=job["model_id"],
            manifest_path=manifest_path,
            wer=0.15,  # Mock WER
            cer=0.08,  # Mock CER
            rtfx=round(total_duration / (datetime.now() - job["started_at"]).total_seconds(), 2),
            p50_latency_ms=p50_latency,
            p99_latency_ms=p99_latency,
            samples_evaluated=total_samples,
            total_duration_s=round(total_duration, 2),
            completed_at=datetime.now().isoformat()
        )
        
        job["status"] = "completed"
        job["result"] = result
        
        await _broadcast_eval_complete(job_id, result)
        
    except Exception as e:
        job["status"] = "failed"
        job["error"] = str(e)
        await _broadcast_eval_error(job_id, str(e))

async def _broadcast_eval_progress(job_id: str, progress: EvaluateProgress):
    """Broadcast progress to WebSocket subscribers"""
    if job_id not in _eval_subscribers:
        return
    
    message = {"type": "progress", "data": progress.dict()}
    
    active_subscribers = []
    for ws in _eval_subscribers[job_id]:
        try:
            await ws.send_text(json.dumps(message))
            active_subscribers.append(ws)
        except:
            pass
    
    _eval_subscribers[job_id] = active_subscribers

async def _broadcast_eval_complete(job_id: str, result: EvaluateResult):
    """Broadcast completion to WebSocket subscribers"""
    if job_id not in _eval_subscribers:
        return
    
    message = {"type": "complete", "data": result.dict()}
    
    for ws in _eval_subscribers[job_id]:
        try:
            await ws.send_text(json.dumps(message))
        except:
            pass
    
    _eval_subscribers[job_id] = []

async def _broadcast_eval_error(job_id: str, error: str):
    """Broadcast error to WebSocket subscribers"""
    if job_id not in _eval_subscribers:
        return
    
    message = {"type": "error", "error": error}
    
    for ws in _eval_subscribers[job_id]:
        try:
            await ws.send_text(json.dumps(message))
        except:
            pass
    
    _eval_subscribers[job_id] = []

def get_eval_job(job_id: str) -> Optional[Dict[str, Any]]:
    """Get evaluation job status"""
    return _eval_jobs.get(job_id)

def add_eval_subscriber(job_id: str, websocket):
    """Add WebSocket subscriber for evaluation progress"""
    if job_id not in _eval_subscribers:
        _eval_subscribers[job_id] = []
    _eval_subscribers[job_id].append(websocket)

def remove_eval_subscriber(job_id: str, websocket):
    """Remove WebSocket subscriber"""
    if job_id in _eval_subscribers:
        try:
            _eval_subscribers[job_id].remove(websocket)
        except ValueError:
            pass