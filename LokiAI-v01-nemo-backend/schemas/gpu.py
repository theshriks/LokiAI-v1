from pydantic import BaseModel
from typing import List


class GPUStats(BaseModel):
    id: int
    name: str
    utilization_pct: float      # 0.0 - 100.0
    vram_used_gb: float
    vram_total_gb: float
    vram_used_pct: float        # computed: used/total*100
    temperature_c: float
    power_draw_w: float
    sm_clock_mhz: int
    dev_mode: bool


class GPUPayload(BaseModel):
    gpus: List[GPUStats]
    timestamp: float            # time.time()
    dev_mode: bool