"""Checkpoint Manager Service for managing model checkpoint files."""
from pathlib import Path
from typing import List, Callable, Dict, Any
from datetime import datetime
import hashlib
import time

import httpx
import torch

from models.checkpoint import CheckpointMetadata, DownloadProgress, CheckpointComparison
from exceptions import FilesystemError, AuthenticationError, NetworkError


class CheckpointManager:
    """Service for managing model checkpoint files on the filesystem."""
    
    def __init__(self, checkpoint_dir: str = "./checkpoints"):
        """Initialize the CheckpointManager.
        
        Args:
            checkpoint_dir: Path to the directory containing checkpoint files
        """
        self.checkpoint_dir = Path(checkpoint_dir)
    
    def scan_checkpoints(self, directory: Path = None) -> List[CheckpointMetadata]:
        """Scan directory for .nemo and .ckpt files.
        
        Args:
            directory: Optional directory to scan. If None, uses self.checkpoint_dir
            
        Returns:
            List of CheckpointMetadata objects for all found checkpoint files
            
        Raises:
            FilesystemError: If directory cannot be accessed
        """
        scan_dir = directory if directory is not None else self.checkpoint_dir
        
        # Create checkpoint directory if it doesn't exist
        try:
            scan_dir.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            raise FilesystemError(
                f"Failed to create checkpoint directory: {scan_dir}",
                details={"error": str(e), "path": str(scan_dir)}
            )
        
        # Scan for checkpoint files
        checkpoints = []
        try:
            for file_path in scan_dir.iterdir():
                # Check if file has checkpoint extension
                if file_path.is_file() and file_path.suffix in [".nemo", ".ckpt"]:
                    try:
                        # Get file stats
                        stat = file_path.stat()
                        
                        # Generate unique ID from file path
                        file_id = hashlib.md5(str(file_path).encode()).hexdigest()
                        
                        # Create metadata object
                        metadata = CheckpointMetadata(
                            id=file_id,
                            name=file_path.name,
                            path=str(file_path.absolute()),
                            size_bytes=stat.st_size,
                            modified_at=datetime.fromtimestamp(stat.st_mtime),
                            file_type=file_path.suffix
                        )
                        checkpoints.append(metadata)
                    except Exception as e:
                        # Skip files that can't be read, but continue scanning
                        continue
        except Exception as e:
            raise FilesystemError(
                f"Failed to scan checkpoint directory: {scan_dir}",
                details={"error": str(e), "path": str(scan_dir)}
            )
        
        return checkpoints
    
    def delete_checkpoint(self, filepath: Path | str) -> bool:
        """Delete checkpoint file from filesystem.
        
        Args:
            filepath: Path to the checkpoint file to delete (Path or string)
            
        Returns:
            True if file was successfully deleted
            
        Raises:
            FilesystemError: If file doesn't exist or deletion fails
        """
        # Convert to Path if string
        file_path = Path(filepath) if isinstance(filepath, str) else filepath
        
        # Check if file exists
        if not file_path.exists():
            raise FilesystemError(
                f"Checkpoint file does not exist: {file_path}",
                details={"path": str(file_path)}
            )
        
        # Check if it's a file (not a directory)
        if not file_path.is_file():
            raise FilesystemError(
                f"Path is not a file: {file_path}",
                details={"path": str(file_path)}
            )
        
        # Attempt to delete the file
        try:
            file_path.unlink()
            return True
        except Exception as e:
            raise FilesystemError(
                f"Failed to delete checkpoint file: {file_path}",
                details={"error": str(e), "path": str(file_path)}
            )
    
    def download_from_ngc(
        self,
        model_id: str,
        api_key: str,
        progress_callback: Callable[[DownloadProgress], None]
    ) -> Path:
        """Download model from NGC with progress streaming.
        
        Args:
            model_id: NGC model identifier (e.g., "nvidia/nemo/model_name")
            api_key: NGC API key for authentication
            progress_callback: Callback function to receive progress updates
            
        Returns:
            Path to the downloaded checkpoint file
            
        Raises:
            AuthenticationError: If API key is invalid (401/403 responses)
            NetworkError: If network failures occur
            FilesystemError: If file cannot be saved
        """
        # Ensure checkpoint directory exists
        try:
            self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            raise FilesystemError(
                f"Failed to create checkpoint directory: {self.checkpoint_dir}",
                details={"error": str(e), "path": str(self.checkpoint_dir)}
            )
        
        # NGC model download using NGC SDK
        # Install: pip install ngc-sdk
        try:
            from ngcsdk import Client
            
            # Create NGC client with API key
            client = Client(api_key=api_key)
            
            # Download the model version
            # target format: org/[team/]name[:version]
            result = client.registry.model.download_version(
                target=model_id,
                destination=str(self.checkpoint_dir),
                progress_callback_func=lambda completed_bytes, failed_bytes, total_bytes, 
                                             completed_count, failed_count, total_count:
                    progress_callback(DownloadProgress(
                        bytes_downloaded=completed_bytes,
                        total_bytes=total_bytes,
                        percentage=(completed_bytes / total_bytes * 100) if total_bytes > 0 else 0,
                        speed_mbps=0.0  # NGC SDK doesn't provide speed info
                    ))
            )
            
            # Find the downloaded file
            # NGC SDK downloads to a subdirectory with the model name
            # Look for files recursively - NGC models may have various extensions
            downloaded_files = []
            
            # First, try to find .nemo files (NeMo's native format)
            nemo_files = list(self.checkpoint_dir.glob("**/*.nemo"))
            if nemo_files:
                downloaded_files.extend(nemo_files)
            
            # Then try .ckpt files (PyTorch Lightning checkpoints)
            if not downloaded_files:
                ckpt_files = list(self.checkpoint_dir.glob("**/*.ckpt"))
                downloaded_files.extend(ckpt_files)
            
            # Try other PyTorch checkpoint formats
            if not downloaded_files:
                for pattern in ["**/*.pt", "**/*.pth", "**/*.bin"]:
                    files = list(self.checkpoint_dir.glob(pattern))
                    downloaded_files.extend(files)
            
            if downloaded_files:
                # Return the most recently modified file
                latest_file = max(downloaded_files, key=lambda p: p.stat().st_mtime)
                
                # If the file is not directly in checkpoint_dir, move it there
                if latest_file.parent != self.checkpoint_dir:
                    import shutil
                    new_path = self.checkpoint_dir / latest_file.name
                    shutil.move(str(latest_file), str(new_path))
                    
                    # Clean up empty parent directories
                    try:
                        parent = latest_file.parent
                        while parent != self.checkpoint_dir and not any(parent.iterdir()):
                            parent.rmdir()
                            parent = parent.parent
                    except:
                        pass  # Ignore cleanup errors
                    
                    return new_path
                else:
                    return latest_file
            else:
                # List what was actually downloaded for debugging
                all_files = list(self.checkpoint_dir.rglob("*"))
                file_list = [str(f.relative_to(self.checkpoint_dir)) for f in all_files if f.is_file()]
                raise FilesystemError(
                    f"Model downloaded but no checkpoint file found. Downloaded files: {file_list[:10]}",
                    details={"model_id": model_id, "result": str(result), "files": file_list[:20]}
                )
                
        except ImportError:
            raise NetworkError(
                f"NGC SDK not installed. Install with: pip install ngcsdk",
                details={"model_id": model_id}
            )
        except Exception as e:
            raise NetworkError(
                f"Failed to download model from NGC: {str(e)}",
                details={"model_id": model_id, "error": str(e)}
            )

    def compare_checkpoints(
        self,
        checkpoint1: Path,
        checkpoint2: Path
    ) -> CheckpointComparison:
        """Load and compare two checkpoint files.
        
        Args:
            checkpoint1: Path to the first checkpoint file
            checkpoint2: Path to the second checkpoint file
            
        Returns:
            CheckpointComparison object with diff information
            
        Raises:
            FilesystemError: If checkpoint files cannot be read
        """
        # Load metadata for both checkpoints
        try:
            metadata1 = self._get_checkpoint_metadata(checkpoint1)
            metadata2 = self._get_checkpoint_metadata(checkpoint2)
        except Exception as e:
            raise FilesystemError(
                f"Failed to load checkpoint metadata",
                details={"error": str(e)}
            )
        
        # Load checkpoint data
        try:
            ckpt1_data = torch.load(checkpoint1, map_location='cpu')
            ckpt2_data = torch.load(checkpoint2, map_location='cpu')
        except Exception as e:
            # Determine which file failed
            failed_file = None
            try:
                torch.load(checkpoint1, map_location='cpu')
            except:
                failed_file = str(checkpoint1)
            
            if failed_file is None:
                try:
                    torch.load(checkpoint2, map_location='cpu')
                except:
                    failed_file = str(checkpoint2)
            
            raise FilesystemError(
                f"Failed to read checkpoint file: {failed_file or 'unknown'}",
                details={"error": str(e), "checkpoint1": str(checkpoint1), "checkpoint2": str(checkpoint2)}
            )
        
        # Extract architecture information from state_dict
        architecture_diff = self._compare_architecture(ckpt1_data, ckpt2_data)
        
        # Extract and compare hyperparameters
        hyperparameters_diff = self._compare_hyperparameters(ckpt1_data, ckpt2_data)
        
        # Extract and compare training metrics
        metrics_diff = self._compare_metrics(ckpt1_data, ckpt2_data)
        
        return CheckpointComparison(
            checkpoint1=metadata1,
            checkpoint2=metadata2,
            architecture_diff=architecture_diff,
            hyperparameters_diff=hyperparameters_diff,
            metrics_diff=metrics_diff
        )
    
    def _get_checkpoint_metadata(self, filepath: Path) -> CheckpointMetadata:
        """Get metadata for a single checkpoint file.
        
        Args:
            filepath: Path to checkpoint file
            
        Returns:
            CheckpointMetadata object
        """
        if not filepath.exists():
            raise FilesystemError(
                f"Checkpoint file does not exist: {filepath}",
                details={"path": str(filepath)}
            )
        
        stat = filepath.stat()
        file_id = hashlib.md5(str(filepath).encode()).hexdigest()
        
        return CheckpointMetadata(
            id=file_id,
            name=filepath.name,
            path=str(filepath.absolute()),
            size_bytes=stat.st_size,
            modified_at=datetime.fromtimestamp(stat.st_mtime),
            file_type=filepath.suffix
        )
    
    def _compare_architecture(self, ckpt1: Dict[str, Any], ckpt2: Dict[str, Any]) -> Dict[str, Any]:
        """Compare model architecture from two checkpoints.
        
        Args:
            ckpt1: First checkpoint data
            ckpt2: Second checkpoint data
            
        Returns:
            Dictionary with architecture comparison
        """
        # Extract state_dict from checkpoints
        state_dict1 = ckpt1.get('state_dict', ckpt1)
        state_dict2 = ckpt2.get('state_dict', ckpt2)
        
        # Get layer names and shapes
        layers1 = {k: list(v.shape) if hasattr(v, 'shape') else None for k, v in state_dict1.items()}
        layers2 = {k: list(v.shape) if hasattr(v, 'shape') else None for k, v in state_dict2.items()}
        
        # Find differences
        only_in_1 = set(layers1.keys()) - set(layers2.keys())
        only_in_2 = set(layers2.keys()) - set(layers1.keys())
        common_layers = set(layers1.keys()) & set(layers2.keys())
        
        # Check for shape differences in common layers
        shape_differences = {}
        for layer in common_layers:
            if layers1[layer] != layers2[layer]:
                shape_differences[layer] = {
                    "checkpoint1": layers1[layer],
                    "checkpoint2": layers2[layer]
                }
        
        return {
            "total_layers_checkpoint1": len(layers1),
            "total_layers_checkpoint2": len(layers2),
            "only_in_checkpoint1": list(only_in_1),
            "only_in_checkpoint2": list(only_in_2),
            "shape_differences": shape_differences,
            "common_layers": len(common_layers)
        }
    
    def _compare_hyperparameters(self, ckpt1: Dict[str, Any], ckpt2: Dict[str, Any]) -> Dict[str, Any]:
        """Compare hyperparameters from two checkpoints.
        
        Args:
            ckpt1: First checkpoint data
            ckpt2: Second checkpoint data
            
        Returns:
            Dictionary with hyperparameter comparison
        """
        # Extract hyperparameters (may be stored in different keys)
        hyper1 = ckpt1.get('hyper_parameters', ckpt1.get('hparams', {}))
        hyper2 = ckpt2.get('hyper_parameters', ckpt2.get('hparams', {}))
        
        # If hyperparameters are not found, try to extract from other common keys
        if not hyper1 and not hyper2:
            # Create a dict of common training parameters
            hyper1 = {
                k: v for k, v in ckpt1.items() 
                if k in ['epoch', 'global_step', 'pytorch-lightning_version', 'lr_schedulers', 'optimizer_states']
            }
            hyper2 = {
                k: v for k, v in ckpt2.items() 
                if k in ['epoch', 'global_step', 'pytorch-lightning_version', 'lr_schedulers', 'optimizer_states']
            }
        
        # Find differences
        all_keys = set(hyper1.keys()) | set(hyper2.keys())
        differences = {}
        
        for key in all_keys:
            val1 = hyper1.get(key)
            val2 = hyper2.get(key)
            
            # Skip complex objects that can't be easily compared
            if isinstance(val1, (dict, list)) or isinstance(val2, (dict, list)):
                if val1 != val2:
                    differences[key] = {
                        "checkpoint1": str(val1)[:100] if val1 else None,
                        "checkpoint2": str(val2)[:100] if val2 else None,
                        "note": "Complex object - showing truncated representation"
                    }
            elif val1 != val2:
                differences[key] = {
                    "checkpoint1": val1,
                    "checkpoint2": val2
                }
        
        return {
            "total_params_checkpoint1": len(hyper1),
            "total_params_checkpoint2": len(hyper2),
            "differences": differences,
            "common_params": len(set(hyper1.keys()) & set(hyper2.keys()))
        }
    
    def _compare_metrics(self, ckpt1: Dict[str, Any], ckpt2: Dict[str, Any]) -> Dict[str, Any]:
        """Compare training metrics from two checkpoints.
        
        Args:
            ckpt1: First checkpoint data
            ckpt2: Second checkpoint data
            
        Returns:
            Dictionary with metrics comparison, or None if no metrics found
        """
        # Common metric keys in PyTorch Lightning checkpoints
        metric_keys = ['epoch', 'global_step', 'callbacks', 'loops']
        
        metrics1 = {}
        metrics2 = {}
        
        # Extract metrics from checkpoint
        for key in metric_keys:
            if key in ckpt1:
                metrics1[key] = ckpt1[key]
            if key in ckpt2:
                metrics2[key] = ckpt2[key]
        
        # Also check for validation/training metrics in callbacks
        if 'callbacks' in ckpt1:
            callbacks1 = ckpt1['callbacks']
            if isinstance(callbacks1, dict):
                for cb_name, cb_data in callbacks1.items():
                    if isinstance(cb_data, dict):
                        for k, v in cb_data.items():
                            if 'loss' in k.lower() or 'metric' in k.lower() or 'score' in k.lower():
                                metrics1[f"callback_{cb_name}_{k}"] = v
        
        if 'callbacks' in ckpt2:
            callbacks2 = ckpt2['callbacks']
            if isinstance(callbacks2, dict):
                for cb_name, cb_data in callbacks2.items():
                    if isinstance(cb_data, dict):
                        for k, v in cb_data.items():
                            if 'loss' in k.lower() or 'metric' in k.lower() or 'score' in k.lower():
                                metrics2[f"callback_{cb_name}_{k}"] = v
        
        if not metrics1 and not metrics2:
            return None
        
        # Compare metrics
        all_keys = set(metrics1.keys()) | set(metrics2.keys())
        differences = {}
        
        for key in all_keys:
            val1 = metrics1.get(key)
            val2 = metrics2.get(key)
            
            # Skip complex objects
            if isinstance(val1, (dict, list)) or isinstance(val2, (dict, list)):
                if val1 != val2:
                    differences[key] = {
                        "checkpoint1": str(val1)[:100] if val1 else None,
                        "checkpoint2": str(val2)[:100] if val2 else None,
                        "note": "Complex object - showing truncated representation"
                    }
            elif val1 != val2:
                differences[key] = {
                    "checkpoint1": val1,
                    "checkpoint2": val2
                }
        
        return {
            "checkpoint1_metrics": metrics1,
            "checkpoint2_metrics": metrics2,
            "differences": differences
        }


