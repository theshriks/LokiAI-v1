import time
import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from schemas.gpu import GPUPayload
from services.gpu_monitor import get_gpu_stats, _nvml_available
from config import settings

router = APIRouter()


@router.websocket("/ws/gpu")
async def gpu_stream(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            stats = await get_gpu_stats()
            payload = GPUPayload(
                gpus=stats,
                timestamp=time.time(),
                dev_mode=settings.dev_mode or not _nvml_available
            )
            await websocket.send_text(payload.model_dump_json())
            try:
                await asyncio.sleep(settings.gpu_poll_interval_ms / 1000)
            except asyncio.CancelledError:
                break  # Clean shutdown requested
    except (WebSocketDisconnect, asyncio.CancelledError):
        pass  # both are clean exits