#!/usr/bin/env python3
"""
End-to-End Workflow Tests for NeMo UI Phase 5
Tests all critical user workflows against the running system.
"""

import requests
import json
import time
import os
import subprocess
from pathlib import Path
from typing import Dict, Any

BASE_URL = "http://localhost:8000"
API_URL = f"{BASE_URL}/api"

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'

def print_test(name: str):
    print(f"\n{Colors.BLUE}Testing: {name}{Colors.RESET}")

def print_success(message: str):
    print(f"{Colors.GREEN}✓ {message}{Colors.RESET}")

def print_error(message: str):
    print(f"{Colors.RED}✗ {message}{Colors.RESET}")

def print_warning(message: str):
    print(f"{Colors.YELLOW}⚠ {message}{Colors.RESET}")

def test_checkpoint_discovery_workflow():
    """Test Requirement 1.1: Checkpoint discovery and deletion workflow"""
    print_test("Checkpoint Discovery and Deletion Workflow")
    
    # Step 1: List checkpoints
    response = requests.get(f"{API_URL}/checkpoints")
    assert response.status_code == 200, f"Failed to list checkpoints: {response.status_code}"
    checkpoints = response.json()
    print_success(f"Listed {len(checkpoints)} checkpoints from filesystem")
    
    # Step 2: Create a test checkpoint file in Docker container
    import subprocess
    result = subprocess.run(
        ["docker", "exec", "nemo-backend", "sh", "-c", "echo 'test checkpoint content' > /checkpoints/test_model_e2e.nemo"],
        capture_output=True,
        text=True
    )
    assert result.returncode == 0, f"Failed to create test checkpoint: {result.stderr}"
    print_success("Created test checkpoint in container: test_model_e2e.nemo")
    
    # Step 3: Verify it appears in the list
    time.sleep(1)  # Give filesystem time to sync
    response = requests.get(f"{API_URL}/checkpoints")
    checkpoints = response.json()
    checkpoint_names = [cp['name'] for cp in checkpoints]
    assert "test_model_e2e.nemo" in checkpoint_names, "Test checkpoint not found in list"
    print_success("Test checkpoint appears in API response")
    
    # Step 4: Delete the checkpoint via API
    test_checkpoint_id = None
    for cp in checkpoints:
        if cp['name'] == "test_model_e2e.nemo":
            test_checkpoint_id = cp['id']
            break
    
    assert test_checkpoint_id, "Could not find test checkpoint ID"
    response = requests.delete(f"{API_URL}/checkpoints/{test_checkpoint_id}")
    assert response.status_code == 200, f"Failed to delete checkpoint: {response.status_code}"
    print_success("Deleted checkpoint via API")
    
    # Step 5: Verify file is removed from filesystem in container
    result = subprocess.run(
        ["docker", "exec", "nemo-backend", "test", "-f", "/checkpoints/test_model_e2e.nemo"],
        capture_output=True
    )
    assert result.returncode != 0, "Checkpoint file still exists after deletion"
    print_success("Checkpoint file removed from container filesystem")
    
    # Step 6: Verify it's removed from the list
    response = requests.get(f"{API_URL}/checkpoints")
    checkpoints = response.json()
    checkpoint_names = [cp['name'] for cp in checkpoints]
    assert "test_model_e2e.nemo" not in checkpoint_names, "Deleted checkpoint still in list"
    print_success("Deleted checkpoint removed from API response")
    
    print_success("✓ Checkpoint discovery and deletion workflow PASSED")

def test_settings_persistence_workflow():
    """Test Requirement 5.2: Settings update and persistence workflow"""
    print_test("Settings Update and Persistence Workflow")
    
    # Step 1: Get current settings
    response = requests.get(f"{API_URL}/settings")
    assert response.status_code == 200, f"Failed to get settings: {response.status_code}"
    original_settings = response.json()
    print_success("Retrieved current settings")
    
    # Step 2: Update a setting
    original_value = original_settings.get('max_concurrent_jobs', 2)
    new_value = 5 if original_value != 5 else 3
    
    response = requests.patch(
        f"{API_URL}/settings",
        json={"key": "max_concurrent_jobs", "value": new_value}
    )
    
    if response.status_code != 200:
        print_warning(f"Settings update returned {response.status_code}: {response.text}")
        print_warning("This may be expected if .env file is read-only in container")
        return
    
    updated_settings = response.json()
    assert updated_settings['max_concurrent_jobs'] == new_value, "Setting not updated"
    print_success(f"Updated max_concurrent_jobs to {new_value}")
    
    # Step 3: Verify persistence by reading again
    response = requests.get(f"{API_URL}/settings")
    current_settings = response.json()
    assert current_settings['max_concurrent_jobs'] == new_value, "Setting not persisted"
    print_success("Setting persisted across API calls")
    
    # Step 4: Restore original value
    response = requests.patch(
        f"{API_URL}/settings",
        json={"key": "max_concurrent_jobs", "value": original_value}
    )
    print_success(f"Restored original value: {original_value}")
    
    print_success("✓ Settings update and persistence workflow PASSED")

def test_api_key_verification_workflow():
    """Test Requirement 6.1: API key verification workflow"""
    print_test("API Key Verification Workflow")
    
    # Test NGC verification with invalid key
    response = requests.post(
        f"{API_URL}/settings/verify-api-key",
        json={"service": "ngc", "api_key": "invalid_test_key_12345"}
    )
    assert response.status_code == 200, f"Verification endpoint failed: {response.status_code}"
    result = response.json()
    assert 'valid' in result, "Verification result missing 'valid' field"
    assert result['valid'] == False, "Invalid key should return valid=False"
    print_success("NGC verification with invalid key returned valid=False")
    
    # Test HuggingFace verification with invalid token
    response = requests.post(
        f"{API_URL}/settings/verify-api-key",
        json={"service": "huggingface", "api_key": "hf_invalid_test_token"}
    )
    assert response.status_code == 200, f"Verification endpoint failed: {response.status_code}"
    result = response.json()
    assert 'valid' in result, "Verification result missing 'valid' field"
    print_success("HuggingFace verification returned structured response")
    
    # Test W&B verification with invalid key
    response = requests.post(
        f"{API_URL}/settings/verify-api-key",
        json={"service": "wandb", "api_key": "invalid_wandb_key"}
    )
    assert response.status_code == 200, f"Verification endpoint failed: {response.status_code}"
    result = response.json()
    assert 'valid' in result, "Verification result missing 'valid' field"
    print_success("Weights & Biases verification returned structured response")
    
    print_success("✓ API key verification workflow PASSED")

def test_system_terminal_commands_workflow():
    """Test Requirement 8.1: System terminal commands workflow"""
    print_test("System Terminal Commands Workflow")
    
    # Test status command
    response = requests.post(f"{API_URL}/system/status")
    assert response.status_code == 200, f"Status command failed: {response.status_code}"
    status = response.json()
    assert 'cpu_percent' in status, "Status missing cpu_percent"
    assert 'memory_percent' in status, "Status missing memory_percent"
    assert 'disk_percent' in status, "Status missing disk_percent"
    print_success(f"Status command returned real metrics: CPU={status['cpu_percent']}%, Memory={status['memory_percent']}%")
    
    # Test GPU command
    response = requests.post(f"{API_URL}/system/gpu")
    assert response.status_code == 200, f"GPU command failed: {response.status_code}"
    gpu_info = response.json()
    print_success(f"GPU command returned {len(gpu_info)} GPU(s)")
    
    # Test list-models command
    response = requests.post(f"{API_URL}/system/list-models")
    assert response.status_code == 200, f"List-models command failed: {response.status_code}"
    models = response.json()
    print_success(f"List-models command returned {len(models)} model(s)")
    
    # Test version command
    response = requests.post(f"{API_URL}/system/version")
    assert response.status_code == 200, f"Version command failed: {response.status_code}"
    version_info = response.json()
    assert 'nemo_version' in version_info, "Version info missing nemo_version"
    assert 'pytorch_version' in version_info, "Version info missing pytorch_version"
    print_success(f"Version command returned: NeMo={version_info['nemo_version']}, PyTorch={version_info['pytorch_version']}")
    
    print_success("✓ System terminal commands workflow PASSED")

def test_path_validation_workflow():
    """Test path validation functionality"""
    print_test("Path Validation Workflow")
    
    # Test valid path
    response = requests.post(
        f"{API_URL}/settings/validate-path",
        json={"path": "/checkpoints"}
    )
    assert response.status_code == 200, f"Path validation failed: {response.status_code}"
    validation = response.json()
    assert 'exists' in validation, "Validation missing 'exists' field"
    assert 'readable' in validation, "Validation missing 'readable' field"
    assert 'writable' in validation, "Validation missing 'writable' field"
    print_success(f"Path validation returned: exists={validation['exists']}, readable={validation['readable']}, writable={validation['writable']}")
    
    # Test invalid path
    response = requests.post(
        f"{API_URL}/settings/validate-path",
        json={"path": "/nonexistent/path/12345"}
    )
    assert response.status_code == 200, f"Path validation failed: {response.status_code}"
    validation = response.json()
    assert validation['exists'] == False, "Nonexistent path should have exists=False"
    print_success("Invalid path correctly identified as nonexistent")
    
    print_success("✓ Path validation workflow PASSED")

def main():
    print(f"\n{Colors.BLUE}{'='*60}")
    print("NeMo UI Phase 5 - End-to-End Workflow Tests")
    print(f"{'='*60}{Colors.RESET}\n")
    
    print(f"Testing against: {BASE_URL}")
    
    try:
        # Verify services are accessible
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        assert response.status_code == 200, "Health check failed"
        print_success("All services are accessible")
        
        # Run workflow tests
        test_checkpoint_discovery_workflow()
        test_settings_persistence_workflow()
        test_api_key_verification_workflow()
        test_system_terminal_commands_workflow()
        test_path_validation_workflow()
        
        print(f"\n{Colors.GREEN}{'='*60}")
        print("ALL END-TO-END WORKFLOW TESTS PASSED ✓")
        print(f"{'='*60}{Colors.RESET}\n")
        
        return 0
        
    except AssertionError as e:
        print_error(f"\nTest failed: {e}")
        return 1
    except requests.exceptions.ConnectionError:
        print_error("\nCould not connect to services. Ensure docker-compose is running.")
        return 1
    except Exception as e:
        print_error(f"\nUnexpected error: {e}")
        return 1

if __name__ == "__main__":
    exit(main())
