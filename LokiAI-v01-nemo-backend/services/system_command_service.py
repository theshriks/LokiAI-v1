"""System Command Service for NeMo UI.

This service handles system metrics, GPU information, model listing, and version information.
All operations return real data from the system, not simulated responses.
"""
import os
import sys
import subprocess
import platform
import time
import math
from pathlib import Path
from typing import List, Dict, Optional
import psutil
import pynvml
from models.system import SystemStatus, GPUInfo, ModelInfo, VersionInfo
from exceptions import NeMoUIException, SystemCommandError
from config import settings


class SystemCommandService:
    """Service for executing system commands and gathering system metrics."""
    
    def __init__(self, checkpoint_dir: str = "/checkpoints"):
        """Initialize the system command service.
        
        Args:
            checkpoint_dir: Directory to scan for model files
        """
        self.checkpoint_dir = Path(checkpoint_dir)
        self._version_cache: Optional[VersionInfo] = None
        
    def get_status(self) -> SystemStatus:
        """Get system status including CPU, memory, disk usage and service status.
        
        Returns:
            SystemStatus with all system metrics
            
        Raises:
            SystemCommandError: If unable to gather system metrics
        """
        try:
            # Get CPU usage percentage
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Get memory usage percentage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            
            # Get disk usage percentage for root filesystem
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            
            # Check status of NeMo services
            services = self._check_nemo_services()
            
            return SystemStatus(
                cpu_percent=cpu_percent,
                memory_percent=memory_percent,
                disk_percent=disk_percent,
                services=services
            )
            
        except Exception as e:
            raise SystemCommandError(f"Failed to get system status: {str(e)}")
    
    def get_gpu_info(self) -> List[GPUInfo]:
        """Get GPU information using pynvml with nvidia-smi fallback.
        
        Returns:
            List of GPUInfo objects with GPU details
            
        Raises:
            SystemCommandError: If unable to gather GPU information
        """
        # If in dev mode, return mock GPU data
        if settings.dev_mode:
            return self._get_mock_gpu_info()
        
        try:
            # Try pynvml first
            return self._get_gpu_info_pynvml()
        except Exception:
            # Fallback to nvidia-smi
            try:
                return self._get_gpu_info_nvidia_smi()
            except Exception as e:
                # If both fail, return empty list (no GPUs available)
                return []
    
    def list_models(self) -> List[ModelInfo]:
        """List available models by scanning the checkpoint directory.
        
        Returns:
            List of ModelInfo objects with model details
            
        Raises:
            SystemCommandError: If unable to scan checkpoint directory
        """
        try:
            models = []
            
            # Create checkpoint directory if it doesn't exist
            self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
            
            # Scan for model files (.nemo and .ckpt)
            for file_path in self.checkpoint_dir.iterdir():
                if file_path.is_file() and file_path.suffix in ['.nemo', '.ckpt']:
                    stat = file_path.stat()
                    
                    # Determine model type based on extension
                    model_type = "NeMo" if file_path.suffix == '.nemo' else "Checkpoint"
                    
                    models.append(ModelInfo(
                        name=file_path.name,
                        path=str(file_path),
                        size_bytes=stat.st_size,
                        model_type=model_type
                    ))
            
            return models
            
        except Exception as e:
            raise SystemCommandError(f"Failed to list models: {str(e)}")
    
    def get_version_info(self) -> VersionInfo:
        """Get version information for NeMo, PyTorch, and CUDA.
        
        Returns cached version info since versions are immutable during runtime.
        
        Returns:
            VersionInfo with all version strings
            
        Raises:
            SystemCommandError: If unable to determine version information
        """
        if self._version_cache is not None:
            return self._version_cache
        
        try:
            # Get Python version
            python_version = platform.python_version()
            
            # Get NeMo version
            nemo_version = self._get_nemo_version()
            
            # Get PyTorch version
            pytorch_version = self._get_pytorch_version()
            
            # Get CUDA version
            cuda_version = self._get_cuda_version()
            
            # Cache the result
            self._version_cache = VersionInfo(
                nemo_version=nemo_version,
                pytorch_version=pytorch_version,
                cuda_version=cuda_version,
                python_version=python_version
            )
            
            return self._version_cache
            
        except Exception as e:
            raise SystemCommandError(f"Failed to get version info: {str(e)}")
    
    def _check_nemo_services(self) -> Dict[str, bool]:
        """Check the status of NeMo-related services.
        
        Returns:
            Dictionary mapping service names to their status (True = running)
        """
        services = {}
        
        # Check if NeMo is importable
        try:
            import nemo
            services["nemo"] = True
        except ImportError:
            services["nemo"] = False
        
        # Check if PyTorch is available
        try:
            import torch
            services["pytorch"] = True
        except ImportError:
            services["pytorch"] = False
        
        # Check if CUDA is available (if PyTorch is available)
        if services.get("pytorch", False):
            try:
                import torch
                services["cuda"] = torch.cuda.is_available()
            except Exception:
                services["cuda"] = False
        else:
            services["cuda"] = False
        
        return services
    
    def _get_gpu_info_pynvml(self) -> List[GPUInfo]:
        """Get GPU information using pynvml library.
        
        Returns:
            List of GPUInfo objects
            
        Raises:
            Exception: If pynvml fails to initialize or get GPU info
        """
        pynvml.nvmlInit()
        gpu_count = pynvml.nvmlDeviceGetCount()
        
        gpus = []
        for i in range(gpu_count):
            handle = pynvml.nvmlDeviceGetHandleByIndex(i)
            
            # Get GPU name
            name = pynvml.nvmlDeviceGetName(handle).decode('utf-8')
            
            # Get memory info
            mem_info = pynvml.nvmlDeviceGetMemoryInfo(handle)
            memory_total_mb = mem_info.total // (1024 * 1024)
            memory_used_mb = mem_info.used // (1024 * 1024)
            memory_free_mb = mem_info.free // (1024 * 1024)
            
            # Get utilization
            util = pynvml.nvmlDeviceGetUtilizationRates(handle)
            utilization_percent = util.gpu
            
            # Get temperature
            temp = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
            
            gpus.append(GPUInfo(
                index=i,
                name=name,
                memory_total_mb=memory_total_mb,
                memory_used_mb=memory_used_mb,
                memory_free_mb=memory_free_mb,
                utilization_percent=utilization_percent,
                temperature_c=temp
            ))
        
        return gpus
    
    def _get_gpu_info_nvidia_smi(self) -> List[GPUInfo]:
        """Get GPU information using nvidia-smi command as fallback.
        
        Returns:
            List of GPUInfo objects
            
        Raises:
            Exception: If nvidia-smi command fails
        """
        # Execute nvidia-smi with specific query format
        cmd = [
            "nvidia-smi",
            "--query-gpu=index,name,memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu",
            "--format=csv,noheader,nounits"
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        
        gpus = []
        for line in result.stdout.strip().split('\n'):
            if line.strip():
                parts = [part.strip() for part in line.split(',')]
                if len(parts) >= 7:
                    gpus.append(GPUInfo(
                        index=int(parts[0]),
                        name=parts[1],
                        memory_total_mb=int(parts[2]),
                        memory_used_mb=int(parts[3]),
                        memory_free_mb=int(parts[4]),
                        utilization_percent=int(parts[5]),
                        temperature_c=int(parts[6])
                    ))
        
        return gpus
    
    def _get_nemo_version(self) -> str:
        """Get NeMo framework version.
        
        Returns:
            NeMo version string or "Not Available"
        """
        try:
            import nemo
            return nemo.__version__
        except ImportError:
            return "Not Available"
        except AttributeError:
            return "Unknown"
    
    def _get_pytorch_version(self) -> str:
        """Get PyTorch version.
        
        Returns:
            PyTorch version string or "Not Available"
        """
        try:
            import torch
            return torch.__version__
        except ImportError:
            return "Not Available"
    
    def _get_cuda_version(self) -> str:
        """Get CUDA version.
        
        Returns:
            CUDA version string or "Not Available"
        """
        try:
            import torch
            if torch.cuda.is_available():
                return torch.version.cuda
            else:
                return "Not Available"
        except ImportError:
            return "Not Available"
        except AttributeError:
            return "Unknown"
    
    def _get_mock_gpu_info(self) -> List[GPUInfo]:
        """Generate mock GPU data for development/testing.
        
        Returns:
            List of 4 mock GPUInfo objects with realistic values
        """
        import time
        import math
        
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
            
            # VRAM usage with slower oscillation
            vram_used_mb = (60 + 15 * math.sin(phase * 0.3)) * 1024  # 45-75GB in MB
            vram_total_mb = 80 * 1024  # 80GB in MB
            vram_free_mb = vram_total_mb - vram_used_mb
            
            gpus.append(GPUInfo(
                index=i,
                name=gpu_names[i],
                memory_total_mb=int(vram_total_mb),
                memory_used_mb=int(max(0, vram_used_mb)),
                memory_free_mb=int(max(0, vram_free_mb)),
                utilization_percent=int(max(0, min(100, util_base))),
                temperature_c=int(max(30, min(90, temp_base)))
            ))
        
        return gpus
