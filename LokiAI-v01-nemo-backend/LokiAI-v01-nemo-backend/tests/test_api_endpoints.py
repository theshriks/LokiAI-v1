"""Integration tests for API endpoints."""
import pytest
from fastapi.testclient import TestClient
from pathlib import Path
import tempfile
import shutil
import sys

# Add backend directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from main import app
from services.checkpoint_manager import CheckpointManager
from services.settings_service import SettingsService


@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    return TestClient(app)


@pytest.fixture
def temp_checkpoint_dir():
    """Create temporary directory for checkpoint tests."""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def temp_env_file():
    """Create temporary .env file for settings tests."""
    temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.env', delete=False)
    temp_path = Path(temp_file.name)
    temp_file.close()
    yield temp_path
    if temp_path.exists():
        temp_path.unlink()


# ============================================================================
# Checkpoint API Tests
# ============================================================================

def test_get_checkpoints_returns_list(client, temp_checkpoint_dir, monkeypatch):
    """Test GET /api/checkpoints returns list of checkpoints."""
    # Create some test checkpoint files
    (temp_checkpoint_dir / "model1.nemo").write_text("fake checkpoint")
    (temp_checkpoint_dir / "model2.ckpt").write_text("fake checkpoint")
    
    # Patch the checkpoint manager to use temp directory
    from routers import checkpoints
    original_manager = checkpoints.checkpoint_manager
    checkpoints.checkpoint_manager = CheckpointManager(str(temp_checkpoint_dir))
    
    try:
        response = client.get("/api/checkpoints")
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 2
        
        # Verify checkpoint metadata structure
        for checkpoint in data:
            assert "id" in checkpoint
            assert "name" in checkpoint
            assert "path" in checkpoint
            assert "size_bytes" in checkpoint
            assert "modified_at" in checkpoint
            assert "file_type" in checkpoint
    finally:
        checkpoints.checkpoint_manager = original_manager


def test_get_checkpoints_empty_directory(client, temp_checkpoint_dir, monkeypatch):
    """Test GET /api/checkpoints with empty directory returns empty list."""
    from routers import checkpoints
    original_manager = checkpoints.checkpoint_manager
    checkpoints.checkpoint_manager = CheckpointManager(str(temp_checkpoint_dir))
    
    try:
        response = client.get("/api/checkpoints")
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 0
    finally:
        checkpoints.checkpoint_manager = original_manager


def test_delete_checkpoint_removes_file(client, temp_checkpoint_dir, monkeypatch):
    """Test DELETE /api/checkpoints/{id} removes file from filesystem."""
    # Create a test checkpoint file
    checkpoint_file = temp_checkpoint_dir / "test_model.nemo"
    checkpoint_file.write_text("fake checkpoint data")
    
    from routers import checkpoints
    original_manager = checkpoints.checkpoint_manager
    checkpoints.checkpoint_manager = CheckpointManager(str(temp_checkpoint_dir))
    
    try:
        # First, get the checkpoint ID
        response = client.get("/api/checkpoints")
        assert response.status_code == 200
        checkpoint_list = response.json()
        assert len(checkpoint_list) == 1
        checkpoint_id = checkpoint_list[0]["id"]
        
        # Verify file exists before deletion
        assert checkpoint_file.exists()
        
        # Delete the checkpoint
        response = client.delete(f"/api/checkpoints/{checkpoint_id}")
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "deleted successfully" in data["message"]
        
        # Verify file no longer exists
        assert not checkpoint_file.exists()
    finally:
        checkpoints.checkpoint_manager = original_manager


def test_delete_checkpoint_nonexistent_returns_404(client, temp_checkpoint_dir, monkeypatch):
    """Test DELETE /api/checkpoints/{id} with nonexistent ID returns 404."""
    from routers import checkpoints
    original_manager = checkpoints.checkpoint_manager
    checkpoints.checkpoint_manager = CheckpointManager(str(temp_checkpoint_dir))
    
    try:
        response = client.delete("/api/checkpoints/nonexistent_id_12345")
        
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
    finally:
        checkpoints.checkpoint_manager = original_manager


# ============================================================================
# Settings API Tests
# ============================================================================

def test_get_settings_returns_settings(client, temp_env_file, monkeypatch):
    """Test GET /api/settings returns settings object."""
    # Create a test .env file
    temp_env_file.write_text(
        "NGC_API_KEY=test_key\n"
        "CHECKPOINT_DIR=/test/checkpoints\n"
        "ENABLE_GPU=true\n"
        "MAX_CONCURRENT_JOBS=4\n"
    )
    
    # Patch the ENV_FILE_PATH
    from routers import settings as settings_router
    original_path = settings_router.ENV_FILE_PATH
    settings_router.ENV_FILE_PATH = temp_env_file
    
    try:
        response = client.get("/api/settings")
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify settings structure
        assert "ngc_api_key" in data
        assert "checkpoint_dir" in data
        assert "enable_gpu" in data
        assert "max_concurrent_jobs" in data
        
        # Verify values
        assert data["ngc_api_key"] == "test_key"
        assert data["checkpoint_dir"] == "/test/checkpoints"
        assert data["enable_gpu"] is True
        assert data["max_concurrent_jobs"] == 4
    finally:
        settings_router.ENV_FILE_PATH = original_path


def test_patch_settings_persists_to_env(client, temp_env_file, monkeypatch):
    """Test PATCH /api/settings persists changes to .env file."""
    # Create initial .env file
    temp_env_file.write_text(
        "NGC_API_KEY=\n"
        "CHECKPOINT_DIR=/checkpoints\n"
        "ENABLE_GPU=true\n"
        "MAX_CONCURRENT_JOBS=2\n"
    )
    
    from routers import settings as settings_router
    original_path = settings_router.ENV_FILE_PATH
    settings_router.ENV_FILE_PATH = temp_env_file
    
    try:
        # Update a setting
        response = client.patch(
            "/api/settings",
            json={"key": "ngc_api_key", "value": "new_api_key_123"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify response contains updated value
        assert data["ngc_api_key"] == "new_api_key_123"
        
        # Verify persistence by loading settings again
        loaded_settings = SettingsService.load_settings(temp_env_file)
        assert loaded_settings.ngc_api_key == "new_api_key_123"
        
        # Verify .env file content
        env_content = temp_env_file.read_text()
        assert "NGC_API_KEY=new_api_key_123" in env_content
    finally:
        settings_router.ENV_FILE_PATH = original_path


def test_patch_settings_invalid_key_returns_400(client, temp_env_file, monkeypatch):
    """Test PATCH /api/settings with invalid key returns 400."""
    from routers import settings as settings_router
    original_path = settings_router.ENV_FILE_PATH
    settings_router.ENV_FILE_PATH = temp_env_file
    
    try:
        response = client.patch(
            "/api/settings",
            json={"key": "invalid_key", "value": "some_value"}
        )
        
        assert response.status_code == 400
        assert "Unknown setting key" in response.json()["detail"]
    finally:
        settings_router.ENV_FILE_PATH = original_path


def test_validate_path_checks_existence(client):
    """Test POST /api/settings/validate-path checks path existence."""
    # Test with existing path (temp directory)
    with tempfile.TemporaryDirectory() as temp_dir:
        response = client.post(
            "/api/settings/validate-path",
            json={"path": temp_dir}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "exists" in data
        assert "readable" in data
        assert "writable" in data
        assert "can_create" in data
        
        # Existing directory should be readable and writable
        assert data["exists"] is True
        assert data["readable"] is True
        assert data["writable"] is True


def test_validate_path_nonexistent_path(client):
    """Test POST /api/settings/validate-path with nonexistent path."""
    response = client.post(
        "/api/settings/validate-path",
        json={"path": "/nonexistent/path/12345"}
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["exists"] is False
    assert data["readable"] is False
    assert data["writable"] is False


@pytest.mark.asyncio
async def test_verify_api_key_makes_real_call(client):
    """Test POST /api/settings/verify-api-key makes real external call."""
    # Test with invalid NGC API key (should make real call and fail)
    response = client.post(
        "/api/settings/verify-api-key",
        json={"service": "ngc", "api_key": "invalid_key_12345"}
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # Verify response structure
    assert "service" in data
    assert "valid" in data
    assert data["service"] == "ngc"
    
    # Invalid key should return valid=False
    assert data["valid"] is False
    assert "error_message" in data


# ============================================================================
# System API Tests
# ============================================================================

def test_post_system_status_returns_metrics(client):
    """Test POST /api/system/status returns real system metrics."""
    response = client.post("/api/system/status")
    
    assert response.status_code == 200
    data = response.json()
    
    # Verify metrics structure
    assert "cpu_percent" in data
    assert "memory_percent" in data
    assert "disk_percent" in data
    assert "services" in data
    
    # Verify metrics are numeric
    assert isinstance(data["cpu_percent"], (int, float))
    assert isinstance(data["memory_percent"], (int, float))
    assert isinstance(data["disk_percent"], (int, float))
    
    # Verify metrics are in valid range
    assert 0 <= data["cpu_percent"] <= 100
    assert 0 <= data["memory_percent"] <= 100
    assert 0 <= data["disk_percent"] <= 100
    
    # Verify services is a dict
    assert isinstance(data["services"], dict)


def test_post_system_gpu_returns_gpu_info(client):
    """Test POST /api/system/gpu returns GPU information."""
    response = client.post("/api/system/gpu")
    
    assert response.status_code == 200
    data = response.json()
    
    # Should return a list (may be empty if no GPUs)
    assert isinstance(data, list)
    
    # If GPUs are present, verify structure
    if len(data) > 0:
        gpu = data[0]
        assert "index" in gpu
        assert "name" in gpu
        assert "memory_total_mb" in gpu
        assert "memory_used_mb" in gpu
        assert "memory_free_mb" in gpu
        assert "utilization_percent" in gpu
        assert "temperature_c" in gpu


def test_post_system_list_models_returns_list(client):
    """Test POST /api/system/list-models returns list of models."""
    response = client.post("/api/system/list-models")
    
    assert response.status_code == 200
    data = response.json()
    
    # Should return a list (may be empty if no models in checkpoint dir)
    assert isinstance(data, list)
    
    # If models are present, verify structure
    if len(data) > 0:
        model = data[0]
        assert "name" in model
        assert "path" in model
        assert "size_bytes" in model
        assert "model_type" in model


def test_post_system_version_returns_versions(client):
    """Test POST /api/system/version returns version information."""
    response = client.post("/api/system/version")
    
    assert response.status_code == 200
    data = response.json()
    
    # Verify version structure
    assert "nemo_version" in data
    assert "pytorch_version" in data
    assert "cuda_version" in data
    assert "python_version" in data
    
    # Verify all are strings
    assert isinstance(data["nemo_version"], str)
    assert isinstance(data["pytorch_version"], str)
    assert isinstance(data["cuda_version"], str)
    assert isinstance(data["python_version"], str)


# ============================================================================
# Health Check Tests
# ============================================================================

def test_health_endpoint_returns_200(client):
    """Test GET /health returns 200 when healthy."""
    response = client.get("/health")
    
    assert response.status_code == 200
    data = response.json()
    
    assert "status" in data
    assert data["status"] == "healthy"
