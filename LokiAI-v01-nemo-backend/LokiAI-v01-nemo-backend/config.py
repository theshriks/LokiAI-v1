from pydantic_settings import BaseSettings
from pathlib import Path
from typing import Optional


class Settings(BaseSettings):
    nemo_repo_path: str = "/workspace/NeMo"
    checkpoint_dir: str = "./checkpoints"  # Local directory for development
    data_dir: str = "/data"
    export_dir: str = "./exports"  # Local directory for exports
    ngc_api_key: str = ""
    hf_token: str = ""
    wb_api_key: str = ""
    huggingface_token: str = ""  # Alias for hf_token
    wandb_api_key: str = ""  # Alias for wb_api_key
    log_dir: str = "./logs"  # Log directory
    enable_gpu: bool = True  # Enable GPU acceleration
    max_concurrent_jobs: int = 2  # Max concurrent training jobs
    dev_mode: bool = True  # Default to True for development
    api_key: str = "nemo-dev-key"
    gpu_poll_interval_ms: int = 2000  # Reduced from 1500ms to 2000ms for better performance
    host: str = "0.0.0.0"
    port: int = 8000

    class Config:
        env_file = "../.env"
        extra = "allow"  # Allow extra fields from .env
        
        @classmethod
        def parse_env_var(cls, field_name: str, raw_val: str):
            """Parse environment variables, handling empty strings."""
            if raw_val == '':
                # Return None for empty strings, let Pydantic use defaults
                return None
            return raw_val


settings = Settings()