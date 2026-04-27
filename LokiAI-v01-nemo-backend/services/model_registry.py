import asyncio
import uuid
import torch
from typing import Dict, List, Optional
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from schemas.models import ModelInfo, LoadedModel, LoadModelRequest, LoadJobStatus, UnloadResult
import logging

logger = logging.getLogger(__name__)

# Module-level registry
_registry: Dict[str, LoadedModel] = {}
_load_jobs: Dict[str, LoadJobStatus] = {}
_executor = ThreadPoolExecutor(max_workers=2)

# Try to import NeMo modules
try:
    from nemo.collections.asr.models import ASRModel
    from nemo.collections.tts.models import SpectrogramGenerator, Vocoder
    _nemo_available = True
except ImportError:
    logger.warning("NeMo not available, using mock data")
    _nemo_available = False

try:
    import pynvml
    pynvml.nvmlInit()
    _nvml_available = True
except ImportError:
    logger.warning("pynvml not available, VRAM tracking disabled")
    _nvml_available = False


def get_available_models() -> List[ModelInfo]:
    """Get list of available models from NeMo registry"""
    models = []
    
    if _nemo_available:
        try:
            # Get ASR models
            asr_models = ASRModel.list_available_models()
            for model_info in asr_models:
                models.append(ModelInfo(
                    id=model_info.pretrained_model_name,
                    name=model_info.pretrained_model_name.split('/')[-1],
                    type="asr",
                    params=_estimate_params(model_info.pretrained_model_name),
                    source="ngc",
                    description=model_info.description or "ASR model from NVIDIA NeMo"
                ))
            
            # Get TTS models
            try:
                tts_models = SpectrogramGenerator.list_available_models()
                for model_info in tts_models:
                    models.append(ModelInfo(
                        id=model_info.pretrained_model_name,
                        name=model_info.pretrained_model_name.split('/')[-1],
                        type="tts",
                        params=_estimate_params(model_info.pretrained_model_name),
                        source="ngc",
                        description=model_info.description or "TTS model from NVIDIA NeMo"
                    ))
            except Exception as e:
                logger.warning(f"Could not load TTS models: {e}")
                
        except Exception as e:
            logger.error(f"Error loading NeMo models: {e}")
            return _get_mock_models()
    else:
        return _get_mock_models()
    
    return models


def _get_mock_models() -> List[ModelInfo]:
    """Fallback mock models when NeMo is not available"""
    return [
        ModelInfo(
            id="nvidia/parakeet-tdt-1.1b",
            name="parakeet-tdt-1.1b",
            type="asr",
            params="1.1B",
            source="ngc",
            description="State-of-the-art ASR model with exceptional accuracy"
        ),
        ModelInfo(
            id="nvidia/canary-1b",
            name="canary-1b", 
            type="asr",
            params="1B",
            source="ngc",
            description="Multilingual ASR model supporting 80+ languages"
        ),
        ModelInfo(
            id="nvidia/fastpitch-hifigan",
            name="fastpitch-hifigan",
            type="tts",
            params="22M",
            source="ngc",
            description="High-quality neural vocoder for fast speech synthesis"
        )
    ]


def _estimate_params(model_name: str) -> str:
    """Estimate parameter count from model name"""
    name_lower = model_name.lower()
    if "1.1b" in name_lower:
        return "1.1B"
    elif "1b" in name_lower:
        return "1B"
    elif "22m" in name_lower:
        return "22M"
    elif "large" in name_lower:
        return "300M+"
    elif "medium" in name_lower:
        return "100M+"
    elif "small" in name_lower:
        return "50M+"
    else:
        return "Unknown"


async def load_model(request: LoadModelRequest) -> str:
    """Start model loading in background thread"""
    job_id = str(uuid.uuid4())
    
    # Initialize job status
    _load_jobs[job_id] = LoadJobStatus(
        job_id=job_id,
        status="pending",
        progress_pct=0
    )
    
    # Start loading in executor
    loop = asyncio.get_event_loop()
    loop.run_in_executor(_executor, _blocking_load, job_id, request)
    
    return job_id


def _blocking_load(job_id: str, request: LoadModelRequest):
    """Synchronous model loading function"""
    try:
        # Update status to loading
        _load_jobs[job_id].status = "loading"
        _load_jobs[job_id].progress_pct = 10
        
        if _nemo_available:
            logger.info(f"Loading model {request.model_id}")
            
            # Determine model type and load accordingly
            if request.source == "local" and request.local_path:
                # Load from local path
                _load_jobs[job_id].progress_pct = 30
                if "asr" in request.local_path.lower():
                    model = ASRModel.restore_from(restore_path=request.local_path)
                    model_type = "asr"
                else:
                    raise ValueError("Unsupported local model type")
            else:
                # Load from NGC/HF
                _load_jobs[job_id].progress_pct = 30
                if any(x in request.model_id.lower() for x in ["parakeet", "canary", "conformer", "citrinet"]):
                    model = ASRModel.from_pretrained(model_name=request.model_id)
                    model_type = "asr"
                elif any(x in request.model_id.lower() for x in ["fastpitch", "hifigan", "tacotron"]):
                    model = SpectrogramGenerator.from_pretrained(model_name=request.model_id)
                    model_type = "tts"
                else:
                    # Default to ASR
                    model = ASRModel.from_pretrained(model_name=request.model_id)
                    model_type = "asr"
            
            _load_jobs[job_id].progress_pct = 70
            
            # Move to GPU if available
            if torch.cuda.is_available():
                if request.target_gpu != "auto":
                    device = f"cuda:{request.target_gpu}"
                else:
                    device = "cuda:0"
                model = model.to(device)
                gpu_id = int(device.split(":")[-1])
            else:
                gpu_id = -1
            
            model.eval()
            _load_jobs[job_id].progress_pct = 90
            
            # Get VRAM usage
            vram_gb = _get_model_vram_usage()
            
            # Add to registry
            loaded_model = LoadedModel(
                id=str(uuid.uuid4()),
                name=request.model_id.split('/')[-1],
                type=model_type,
                status="online",
                vram_gb=vram_gb,
                gpu_id=gpu_id,
                loaded_at=datetime.now(),
                rtfx=None
            )
            
            _registry[loaded_model.id] = loaded_model
            
            # Store model reference (in real implementation, you'd want better model management)
            setattr(loaded_model, '_model_ref', model)
            
        else:
            # Mock loading for development
            import time
            time.sleep(2)  # Simulate loading time
            
            loaded_model = LoadedModel(
                id=str(uuid.uuid4()),
                name=request.model_id.split('/')[-1],
                type="asr",
                status="online", 
                vram_gb=2.5,
                gpu_id=0,
                loaded_at=datetime.now(),
                rtfx=1200.0
            )
            _registry[loaded_model.id] = loaded_model
        
        # Mark job as completed
        _load_jobs[job_id].status = "loaded"
        _load_jobs[job_id].progress_pct = 100
        
        logger.info(f"Model {request.model_id} loaded successfully")
        
    except Exception as e:
        logger.error(f"Failed to load model {request.model_id}: {e}")
        _load_jobs[job_id].status = "failed"
        _load_jobs[job_id].error = str(e)


def get_load_job_status(job_id: str) -> Optional[LoadJobStatus]:
    """Get status of a loading job"""
    return _load_jobs.get(job_id)


def get_loaded_models() -> List[LoadedModel]:
    """Get all loaded models with live VRAM data"""
    models = []
    for model in _registry.values():
        # Update VRAM if possible
        if _nvml_available and model.gpu_id >= 0:
            try:
                handle = pynvml.nvmlDeviceGetHandleByIndex(model.gpu_id)
                mem_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
                # This is total VRAM usage, not per-model (would need more sophisticated tracking)
                model.vram_gb = mem_info.used / (1024**3)
            except Exception:
                pass
        models.append(model)
    return models


def unload_model(model_id: str) -> UnloadResult:
    """Unload a model and free GPU memory"""
    if model_id not in _registry:
        raise ValueError(f"Model {model_id} not found")
    
    model = _registry[model_id]
    vram_before = model.vram_gb
    
    # Clean up model reference
    if hasattr(model, '_model_ref'):
        del model._model_ref
    
    # Remove from registry
    del _registry[model_id]
    
    # Clear GPU cache
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    
    vram_freed = vram_before  # Simplified - in reality you'd measure before/after
    
    return UnloadResult(
        status="unloaded",
        vram_freed_gb=vram_freed
    )


def get_model_info(model_id: str) -> Optional[LoadedModel]:
    """Get detailed info for a specific loaded model"""
    return _registry.get(model_id)


def _get_model_vram_usage() -> float:
    """Get current VRAM usage in GB"""
    if torch.cuda.is_available():
        return torch.cuda.memory_allocated() / (1024**3)
    return 0.0