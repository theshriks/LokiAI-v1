"""Property-based tests for health check endpoint."""
import pytest
from hypothesis import given, strategies as st, settings as hypothesis_settings
from fastapi.testclient import TestClient
from pathlib import Path
import tempfile
import shutil

from main import app

client = TestClient(app)


@hypothesis_settings(max_examples=100, deadline=None)
@given(st.just(None))  # No randomization needed, just run 100 times
def test_health_endpoint_returns_200_when_healthy(_):
    """
    Feature: nemo-ui-phase5-polish-deploy, Property 35: Health Endpoint Returns 200 When Healthy
    
    **Validates: Requirements 16.1**
    
    For any healthy backend service, the /health endpoint should return HTTP 200 status.
    """
    response = client.get("/health")
    
    # Should return 200 status
    assert response.status_code == 200
    
    # Should return JSON
    data = response.json()
    
    # Should have status field
    assert "status" in data
    assert data["status"] in ["healthy", "unhealthy"]
    
    # Should have checks field
    assert "checks" in data
    assert isinstance(data["checks"], dict)


@hypothesis_settings(max_examples=100, deadline=None)
@given(st.just(None))  # No randomization needed, just run 100 times
def test_health_check_verifies_filesystem_access(_):
    """
    Feature: nemo-ui-phase5-polish-deploy, Property 36: Health Check Verifies Filesystem Access
    
    **Validates: Requirements 16.3**
    
    For any health check request, the health check should verify access to critical 
    directories (checkpoints, logs).
    """
    response = client.get("/health")
    
    assert response.status_code == 200
    data = response.json()
    
    # Should have checks dictionary
    assert "checks" in data
    checks = data["checks"]
    
    # Should verify checkpoint directory access
    assert "checkpoint_dir_accessible" in checks
    assert isinstance(checks["checkpoint_dir_accessible"], bool)
    
    # Should verify log directory access
    assert "log_dir_accessible" in checks
    assert isinstance(checks["log_dir_accessible"], bool)
    
    # Should verify PyTorch availability
    assert "pytorch_available" in checks
    assert isinstance(checks["pytorch_available"], bool)
    
    # Should verify CUDA availability (may be False on systems without GPU)
    assert "cuda_available" in checks
    assert isinstance(checks["cuda_available"], bool)
    
    # Should verify NeMo availability
    assert "nemo_available" in checks
    assert isinstance(checks["nemo_available"], bool)


def test_health_endpoint_structure():
    """Test that health endpoint returns all required fields."""
    response = client.get("/health")
    
    assert response.status_code == 200
    data = response.json()
    
    # Required fields
    required_fields = [
        "status",
        "checks",
        "nemo_version",
        "torch_version",
        "cuda_available",
        "gpu_count",
        "python_version"
    ]
    
    for field in required_fields:
        assert field in data, f"Missing required field: {field}"
    
    # Type checks
    assert isinstance(data["status"], str)
    assert isinstance(data["checks"], dict)
    assert isinstance(data["cuda_available"], bool)
    assert isinstance(data["gpu_count"], int)
    assert data["gpu_count"] >= 0


def test_health_status_reflects_critical_checks():
    """Test that overall status reflects critical filesystem checks."""
    response = client.get("/health")
    
    assert response.status_code == 200
    data = response.json()
    
    checks = data["checks"]
    status = data["status"]
    
    # If critical checks pass, status should be healthy
    critical_checks = [
        "checkpoint_dir_accessible",
        "log_dir_accessible",
        "pytorch_available"
    ]
    
    all_critical_pass = all(checks.get(check, False) for check in critical_checks)
    
    if all_critical_pass:
        assert status == "healthy"
    else:
        assert status == "unhealthy"
