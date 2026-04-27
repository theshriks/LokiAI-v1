import time
import math
from typing import List
from schemas.gpu import GPUStats
from config import settings

# Module-level init — called once on import
try:
    import pynvml
    pynvml.nvmlInit()
    _nvml_available = True
except Exception:
    _nvml_available = False


async def get_gpu_stats() -> List[GPUStats]:
    """
    If _nvml_available and not settings.dev_mode: return real pynvml data
    If settings.dev_mode or not _nvml_available: return DEV_MODE fake data
    Never raise — always return a list (empty if 0 GPUs)
    """
    if _nvml_available and not settings.dev_mode:
        return _get_real_gpu_stats()
    else:
        return _get_dev_gpu_stats()


def _get_dev_gpu_stats() -> List[GPUStats]:
    """
    Returns 4 fake GPU entries with sine-wave oscillating values.
    Uses time.time() to compute the wave phase.
    Each GPU has a different phase offset so they don't all move together.
    Values stay in realistic ranges: util 45-95%, temp 65-82°C, power 250-700W for H100
    """
    current_time = time.time()
    gpus = []
    
    gpu_names = [
        "NVIDIA H100 SXM5 80GB",
        "NVIDIA H100 SXM5 80GB", 
        "NVIDIA A100-SXM4-80GB",
        "NVIDIA A100-SXM4-80GB"
    ]
    
    for i in range(4):
        # Different phase offset for each GPU
        phase = current_time * 0.5 + (i * math.pi / 2)
        
        # Sine wave oscillation with realistic ranges
        util_base = 70 + 25 * math.sin(phase)  # 45-95%
        temp_base = 73.5 + 8.5 * math.sin(phase * 0.8)  # 65-82°C
        power_base = 475 + 225 * math.sin(phase * 1.2)  # 250-700W
        
        # VRAM usage with slower oscillation
        vram_used_base = 60 + 15 * math.sin(phase * 0.3)  # 45-75GB
        vram_total = 80.0
        
        gpus.append(GPUStats(
            id=i,
            name=gpu_names[i],
            utilization_pct=max(0, min(100, util_base)),
            vram_used_gb=max(0, min(vram_total, vram_used_base)),
            vram_total_gb=vram_total,
            vram_used_pct=max(0, min(100, (vram_used_base / vram_total) * 100)),
            temperature_c=max(30, min(90, temp_base)),
            power_draw_w=max(100, min(800, power_base)),
            sm_clock_mhz=int(1400 + 200 * math.sin(phase * 0.6)),  # 1200-1600 MHz
            dev_mode=True
        ))
    
    return gpus


def _get_real_gpu_stats() -> List[GPUStats]:
    """Real pynvml calls. Wraps each GPU read in try/except NVMLError."""
    if not _nvml_available:
        return []
    
    gpus = []
    try:
        count = pynvml.nvmlDeviceGetCount()
        
        for i in range(count):
            try:
                handle = pynvml.nvmlDeviceGetHandleByIndex(i)
                name = pynvml.nvmlDeviceGetName(handle).decode('utf-8')
                util = pynvml.nvmlDeviceGetUtilizationRates(handle).gpu
                mem = pynvml.nvmlDeviceGetMemoryInfo(handle)
                temp = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
                power = pynvml.nvmlDeviceGetPowerUsage(handle) / 1000.0  # Convert to watts
                clock = pynvml.nvmlDeviceGetClockInfo(handle, pynvml.NVML_CLOCK_SM)
                
                vram_used_gb = mem.used / (1024**3)
                vram_total_gb = mem.total / (1024**3)
                vram_used_pct = (mem.used / mem.total) * 100
                
                gpus.append(GPUStats(
                    id=i,
                    name=name,
                    utilization_pct=float(util),
                    vram_used_gb=vram_used_gb,
                    vram_total_gb=vram_total_gb,
                    vram_used_pct=vram_used_pct,
                    temperature_c=float(temp),
                    power_draw_w=power,
                    sm_clock_mhz=clock,
                    dev_mode=False
                ))
            except Exception:
                # Skip this GPU if we can't read it
                continue
                
    except Exception:
        # Return empty list if we can't get GPU count
        pass
    
    return gpus