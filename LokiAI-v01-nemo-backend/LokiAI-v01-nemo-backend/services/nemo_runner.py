import subprocess
import asyncio
import signal
import uuid
import re
import time
import json
from pathlib import Path
from typing import Literal, Optional, Dict, Any, List
from datetime import datetime
from collections import deque
from dataclasses import dataclass, field

from config import settings
from schemas.training import TrainingRunRequest, LogMessage

@dataclass
class TrainingRun:
    run_id: str
    run_name: str
    process: Optional[subprocess.Popen] = None
    status: Literal["queued", "running", "done", "failed", "stopped"] = "queued"
    log_buffer: deque = field(default_factory=lambda: deque(maxlen=10000))
    metrics: Dict[str, Any] = field(default_factory=dict)
    start_time: datetime = field(default_factory=datetime.now)
    end_time: Optional[datetime] = None
    pid: Optional[int] = None
    return_code: Optional[int] = None
    error_message: Optional[str] = None
    log_file_path: Optional[Path] = None

# Global storage for training runs
_runs: Dict[str, TrainingRun] = {}
_log_subscribers: Dict[str, List] = {}  # run_id -> list of websocket connections

def get_nemo_script_path() -> Path:
    """Get the path to the NeMo fine-tuning script"""
    # Look for the script in the NeMo directory
    possible_paths = [
        Path("NeMo-main/NeMo-main/examples/asr/speech_to_text_finetune.py"),
        Path("../NeMo-main/NeMo-main/examples/asr/speech_to_text_finetune.py"),
        Path("../../NeMo-main/NeMo-main/examples/asr/speech_to_text_finetune.py"),
    ]
    
    for path in possible_paths:
        if path.exists():
            return path.resolve()
    
    raise FileNotFoundError("Could not find NeMo speech_to_text_finetune.py script")

def build_training_command(request: TrainingRunRequest) -> List[str]:
    """
    Build the training command for NeMo fine-tuning.
    Uses Hydra configuration overrides.
    """
    script_path = get_nemo_script_path()
    
    # Create checkpoint directory
    checkpoint_dir = Path(settings.checkpoint_dir) / request.run_name
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    
    # Base command
    cmd = [
        "python", str(script_path),
        f"init_from_pretrained_model={request.base_model}",
        f"name={request.run_name}",
        f"trainer.devices={request.gpus}",
        f"trainer.max_epochs={request.max_epochs}",
        f"trainer.precision={request.precision}",
        f"model.train_ds.manifest_filepath={request.dataset_train_manifest}",
        f"model.validation_ds.manifest_filepath={request.dataset_val_manifest}",
        f"model.train_ds.batch_size={request.batch_size}",
        f"model.validation_ds.batch_size={request.batch_size}",
        f"model.optim.lr={request.learning_rate}",
        f"model.optim.sched.name={request.lr_scheduler}",
        f"exp_manager.exp_dir={checkpoint_dir}",
        f"exp_manager.name={request.run_name}",
    ]
    
    # Add LoRA specific parameters if needed
    if request.task == "lora" and request.lora_rank:
        cmd.extend([
            f"model.lora.rank={request.lora_rank}",
            f"model.lora.alpha={request.lora_alpha or request.lora_rank * 2}",
        ])
    
    # Add checkpoint parameters
    if request.checkpoint_every_n_steps:
        cmd.append(f"trainer.val_check_interval={request.checkpoint_every_n_steps}")
    
    if request.save_top_k:
        cmd.append(f"exp_manager.checkpoint_callback_params.save_top_k={request.save_top_k}")
    
    if request.monitor_metric:
        cmd.append(f"exp_manager.checkpoint_callback_params.monitor={request.monitor_metric}")
    
    return cmd

async def start_run(request: TrainingRunRequest) -> TrainingRun:
    """
    Start a training run with the given configuration.
    """
    run_id = str(uuid.uuid4())
    
    try:
        # Build command
        cmd = build_training_command(request)
        
        # Create log file
        log_dir = Path(settings.checkpoint_dir) / request.run_name
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = log_dir / "train.log"
        
        # Start process
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            universal_newlines=True
        )
        
        # Create training run
        run = TrainingRun(
            run_id=run_id,
            run_name=request.run_name,
            process=process,
            status="running",
            pid=process.pid,
            log_file_path=log_file
        )
        
        _runs[run_id] = run
        _log_subscribers[run_id] = []
        
        # Start background task to stream output
        asyncio.create_task(_stream_output(run_id))
        
        return run
        
    except Exception as e:
        # Create failed run
        run = TrainingRun(
            run_id=run_id,
            run_name=request.run_name,
            status="failed",
            error_message=str(e)
        )
        _runs[run_id] = run
        return run

async def _stream_output(run_id: str) -> None:
    """
    Background task to stream process output and parse metrics.
    """
    run = _runs.get(run_id)
    if not run or not run.process:
        return
    
    try:
        # Open log file for writing
        log_file = open(run.log_file_path, 'w') if run.log_file_path else None
        
        # Read output line by line
        while True:
            line = await asyncio.get_event_loop().run_in_executor(
                None, run.process.stdout.readline
            )
            
            if not line:
                break
                
            line = line.rstrip('\n\r')
            
            # Add to buffer
            run.log_buffer.append(line)
            
            # Write to log file
            if log_file:
                log_file.write(line + '\n')
                log_file.flush()
            
            # Parse metrics
            _parse_metrics(line, run)
            
            # Broadcast to subscribers
            await _broadcast_log_line(run_id, line)
        
        # Process finished
        return_code = run.process.wait()
        run.return_code = return_code
        run.end_time = datetime.now()
        
        if return_code == 0:
            run.status = "done"
        else:
            run.status = "failed"
            run.error_message = f"Process exited with code {return_code}"
        
        # Broadcast completion
        await _broadcast_completion(run_id, return_code)
        
    except Exception as e:
        run.status = "failed"
        run.error_message = str(e)
        run.end_time = datetime.now()
        await _broadcast_completion(run_id, -1)
    
    finally:
        if log_file:
            log_file.close()

def _parse_metrics(line: str, run: TrainingRun) -> None:
    """
    Parse training metrics from log lines.
    NeMo logs contain patterns like:
    - "Epoch 1/10, global_step=100, train_loss=0.342, val_wer=0.142"
    - "[NeMo INFO] Step 1000 | Loss: 0.21 | WER: 8.1%"
    """
    patterns = {
        "step": [r"global_step[=:\s]+(\d+)", r"[Ss]tep[=:\s]+(\d+)"],
        "loss": [r"train_loss[=:\s]+([0-9.]+)", r"[Ll]oss[=:\s:]+([0-9.]+)"],
        "wer": [r"val_wer[=:\s]+([0-9.]+)", r"[Ww][Ee][Rr][=:\s:%]+([0-9.]+)"],
        "epoch": [r"[Ee]poch[=:\s]+(\d+)"],
    }
    
    for metric, pats in patterns.items():
        for pat in pats:
            match = re.search(pat, line)
            if match:
                try:
                    value = float(match.group(1))
                    run.metrics[metric] = value
                    # Also store timestamp for charting
                    run.metrics[f"{metric}_timestamp"] = time.time()
                except ValueError:
                    pass
                break

async def _broadcast_log_line(run_id: str, line: str):
    """Broadcast log line to all subscribers"""
    if run_id not in _log_subscribers:
        return
    
    message = LogMessage(type="log", line=line)
    
    # Remove disconnected subscribers
    active_subscribers = []
    for ws in _log_subscribers[run_id]:
        try:
            await ws.send_text(message.json())
            active_subscribers.append(ws)
        except:
            pass  # Connection closed
    
    _log_subscribers[run_id] = active_subscribers

async def _broadcast_metrics(run_id: str):
    """Broadcast current metrics to all subscribers"""
    run = _runs.get(run_id)
    if not run or run_id not in _log_subscribers:
        return
    
    message = LogMessage(type="metrics", data=run.metrics)
    
    active_subscribers = []
    for ws in _log_subscribers[run_id]:
        try:
            await ws.send_text(message.json())
            active_subscribers.append(ws)
        except:
            pass
    
    _log_subscribers[run_id] = active_subscribers

async def _broadcast_completion(run_id: str, return_code: int):
    """Broadcast completion message to all subscribers"""
    if run_id not in _log_subscribers:
        return
    
    message = LogMessage(type="complete", return_code=return_code)
    
    for ws in _log_subscribers[run_id]:
        try:
            await ws.send_text(message.json())
        except:
            pass
    
    # Clear subscribers
    _log_subscribers[run_id] = []

def stop_run(run_id: str) -> bool:
    """
    Stop a training run by sending SIGTERM, then SIGKILL if needed.
    """
    run = _runs.get(run_id)
    if not run or not run.process:
        return False
    
    try:
        # Send SIGTERM
        run.process.send_signal(signal.SIGTERM)
        
        # Wait up to 10 seconds for graceful shutdown
        try:
            run.process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            # Force kill
            run.process.kill()
            run.process.wait()
        
        run.status = "stopped"
        run.end_time = datetime.now()
        return True
        
    except Exception as e:
        run.error_message = str(e)
        return False

def get_run(run_id: str) -> Optional[TrainingRun]:
    """Get a training run by ID"""
    return _runs.get(run_id)

def get_all_runs() -> List[TrainingRun]:
    """Get all training runs"""
    return list(_runs.values())

def add_log_subscriber(run_id: str, websocket):
    """Add a WebSocket subscriber for log streaming"""
    if run_id not in _log_subscribers:
        _log_subscribers[run_id] = []
    _log_subscribers[run_id].append(websocket)

def remove_log_subscriber(run_id: str, websocket):
    """Remove a WebSocket subscriber"""
    if run_id in _log_subscribers:
        try:
            _log_subscribers[run_id].remove(websocket)
        except ValueError:
            pass