"""Tests for SystemCommandService."""
import pytest
from hypothesis import given, strategies as st
from pathlib import Path
import tempfile
import shutil
from unittest.mock import patch, MagicMock

from services.system_command_service import SystemCommandService
from models.system import SystemStatus, GPUInfo, ModelInfo, VersionInfo


# Property Tests

def test_system_status_returns_required_metrics(temp_checkpoint_dir):
    """
    Feature: nemo-ui-phase5-polish-deploy, Property 15: System Status Returns Required Metrics
    
    For any system status request, the response should include cpu_percent, 
    memory_percent, disk_percent, and services fields.
    
    Validates: Requirements 8.2, 8.3, 8.4
    """
    service = SystemCommandService(str(temp_checkpoint_dir))
    
    # Mock psutil to return predictable values
    with patch('services.system_command_service.psutil') as mock_psutil:
        mock_psutil.cpu_percent.return_value = 45.5
        mock_psutil.virtual_memory.return_value = MagicMock(percent=67.2)
        mock_psutil.disk_usage.return_value = MagicMock(
            used=500 * 1024**3,  # 500GB used
            total=1000 * 1024**3  # 1TB total
        )
        
        status = service.get_status()
        
        # Verify all required fields are present
        assert hasattr(status, 'cpu_percent')
        assert hasattr(status, 'memory_percent')
        assert hasattr(status, 'disk_percent')
        assert hasattr(status, 'services')
        
        # Verify field types
        assert isinstance(status.cpu_percent, float)
        assert isinstance(status.memory_percent, float)
        assert isinstance(status.disk_percent, float)
        assert isinstance(status.services, dict)
        
        # Verify reasonable ranges
        assert 0 <= status.cpu_percent <= 100
        assert 0 <= status.memory_percent <= 100
        assert 0 <= status.disk_percent <= 100


@given(st.integers(min_value=0, max_value=8))
def test_gpu_command_returns_gpu_information(gpu_count):
    """
    Feature: nemo-ui-phase5-polish-deploy, Property 16: GPU Command Returns GPU Information
    
    For any GPU command request on a system with GPUs, the response should include 
    GPU model, memory, utilization, and temperature for each GPU.
    
    Validates: Requirements 9.2, 9.3
    """
    import tempfile
    import shutil
    from pathlib import Path
    
    # Create temporary directory for this test
    temp_dir = tempfile.mkdtemp()
    try:
        service = SystemCommandService(str(temp_dir))
        
        # Mock pynvml to simulate GPU presence
        with patch('services.system_command_service.pynvml') as mock_pynvml:
            mock_pynvml.nvmlDeviceGetCount.return_value = gpu_count
            
            # Create mock GPU handles and data
            for i in range(gpu_count):
                mock_handle = MagicMock()
                mock_pynvml.nvmlDeviceGetHandleByIndex.return_value = mock_handle
                mock_pynvml.nvmlDeviceGetName.return_value = f"GPU {i}".encode('utf-8')
                
                # Mock memory info
                mock_mem = MagicMock()
                mock_mem.total = 8 * 1024**3  # 8GB
                mock_mem.used = 2 * 1024**3   # 2GB
                mock_mem.free = 6 * 1024**3   # 6GB
                mock_pynvml.nvmlDeviceGetMemoryInfo.return_value = mock_mem
                
                # Mock utilization
                mock_util = MagicMock()
                mock_util.gpu = 75
                mock_pynvml.nvmlDeviceGetUtilizationRates.return_value = mock_util
                
                # Mock temperature
                mock_pynvml.nvmlDeviceGetTemperature.return_value = 65
            
            gpu_info = service.get_gpu_info()
            
            # Verify correct number of GPUs returned
            assert len(gpu_info) == gpu_count
            
            # Verify each GPU has required fields
            for gpu in gpu_info:
                assert hasattr(gpu, 'index')
                assert hasattr(gpu, 'name')
                assert hasattr(gpu, 'memory_total_mb')
                assert hasattr(gpu, 'memory_used_mb')
                assert hasattr(gpu, 'memory_free_mb')
                assert hasattr(gpu, 'utilization_percent')
                assert hasattr(gpu, 'temperature_c')
                
                # Verify field types
                assert isinstance(gpu.index, int)
                assert isinstance(gpu.name, str)
                assert isinstance(gpu.memory_total_mb, int)
                assert isinstance(gpu.memory_used_mb, int)
                assert isinstance(gpu.memory_free_mb, int)
                assert isinstance(gpu.utilization_percent, int)
                assert isinstance(gpu.temperature_c, int)
                
                # Verify reasonable ranges
                assert gpu.index >= 0
                assert len(gpu.name) > 0
                assert gpu.memory_total_mb > 0
                assert gpu.memory_used_mb >= 0
                assert gpu.memory_free_mb >= 0
                assert 0 <= gpu.utilization_percent <= 100
                assert gpu.temperature_c > 0
    finally:
        shutil.rmtree(temp_dir)


@given(
    st.lists(
        st.tuples(
            st.text(min_size=1, max_size=50, alphabet=st.characters(blacklist_categories=('Cs',), blacklist_characters='\x00')),
            st.sampled_from([".nemo", ".ckpt"])
        ),
        min_size=0,
        max_size=10
    )
)
def test_list_models_scans_checkpoint_directory(model_files):
    """
    Feature: nemo-ui-phase5-polish-deploy, Property 18: List Models Scans Checkpoint Directory
    
    For any list-models command request, the response should include all model files 
    found in the /checkpoints directory.
    
    Validates: Requirements 10.2, 10.3
    """
    import tempfile
    import shutil
    from pathlib import Path
    
    # Create temporary directory for this test
    temp_dir = tempfile.mkdtemp()
    try:
        temp_checkpoint_dir = Path(temp_dir)
        service = SystemCommandService(str(temp_checkpoint_dir))
        
        # Create model files in the checkpoint directory
        created_files = []
        unique_filenames = set()
        for filename, ext in model_files:
            # Sanitize filename for filesystem safety
            safe_filename = "".join(c for c in filename if c.isalnum() or c in "._- ")
            if safe_filename:  # Only create if filename is not empty after sanitization
                full_filename = f"{safe_filename}{ext}"
                # Only create if we haven't seen this filename before
                if full_filename not in unique_filenames:
                    unique_filenames.add(full_filename)
                    try:
                        file_path = temp_checkpoint_dir / full_filename
                        file_path.write_text("fake model data")
                        created_files.append(file_path)
                    except (OSError, UnicodeError):
                        # Skip files that can't be created on this filesystem
                        continue
        
        models = service.list_models()
        
        # Verify correct number of models found (only count successfully created files)
        assert len(models) == len(created_files), f"Expected {len(created_files)} models, found {len(models)}"
        
        # Verify each model has required fields
        for model in models:
            assert hasattr(model, 'name')
            assert hasattr(model, 'path')
            assert hasattr(model, 'size_bytes')
            assert hasattr(model, 'model_type')
            
            # Verify field types
            assert isinstance(model.name, str)
            assert isinstance(model.path, str)
            assert isinstance(model.size_bytes, int)
            assert isinstance(model.model_type, str)
            
            # Verify field values
            assert len(model.name) > 0
            assert len(model.path) > 0
            assert model.size_bytes >= 0
            assert model.model_type in ["NeMo", "Checkpoint"]
            
            # Verify model type matches extension
            if model.name.endswith('.nemo'):
                assert model.model_type == "NeMo"
            elif model.name.endswith('.ckpt'):
                assert model.model_type == "Checkpoint"
    finally:
        shutil.rmtree(temp_dir)


def test_version_command_returns_all_versions(temp_checkpoint_dir):
    """
    Feature: nemo-ui-phase5-polish-deploy, Property 17: Version Command Returns All Versions
    
    For any version command request, the response should include NeMo, PyTorch, 
    and CUDA version information.
    
    Validates: Requirements 11.2, 11.3
    """
    service = SystemCommandService(str(temp_checkpoint_dir))
    
    # Mock version detection methods
    with patch.object(service, '_get_nemo_version', return_value="1.20.0"), \
         patch.object(service, '_get_pytorch_version', return_value="2.0.1"), \
         patch.object(service, '_get_cuda_version', return_value="11.8"), \
         patch('services.system_command_service.platform') as mock_platform:
        
        mock_platform.python_version.return_value = "3.9.16"
        
        version_info = service.get_version_info()
        
        # Verify all required fields are present
        assert hasattr(version_info, 'nemo_version')
        assert hasattr(version_info, 'pytorch_version')
        assert hasattr(version_info, 'cuda_version')
        assert hasattr(version_info, 'python_version')
        
        # Verify field types
        assert isinstance(version_info.nemo_version, str)
        assert isinstance(version_info.pytorch_version, str)
        assert isinstance(version_info.cuda_version, str)
        assert isinstance(version_info.python_version, str)
        
        # Verify fields are not empty
        assert len(version_info.nemo_version) > 0
        assert len(version_info.pytorch_version) > 0
        assert len(version_info.cuda_version) > 0
        assert len(version_info.python_version) > 0
        
        # Verify caching works (second call should return same object)
        version_info_2 = service.get_version_info()
        assert version_info is version_info_2


# Unit tests will be implemented in Task 4


def test_placeholder():
    """Placeholder test to ensure pytest runs."""
    assert True
