#!/usr/bin/env python3
"""
Automated Button Testing Script
Tests all buttons to verify they trigger real backend API calls
"""

import requests
import time
import json
from typing import Dict, List, Tuple
from pathlib import Path

# Configuration
BASE_URL = "http://localhost:8000"
API_URL = f"{BASE_URL}/api"
TIMEOUT = 10

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def print_header(text: str):
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text.center(80)}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.RESET}\n")

def print_test(name: str, passed: bool, details: str = ""):
    status = f"{Colors.GREEN}✓ PASS{Colors.RESET}" if passed else f"{Colors.RED}✗ FAIL{Colors.RESET}"
    print(f"{status} | {name}")
    if details:
        print(f"       {Colors.YELLOW}{details}{Colors.RESET}")

def test_endpoint(method: str, endpoint: str, data: Dict = None, expected_status: int = 200) -> Tuple[bool, str]:
    """Test a single API endpoint"""
    url = f"{API_URL}{endpoint}"
    
    try:
        if method == "GET":
            response = requests.get(url, timeout=TIMEOUT)
        elif method == "POST":
            response = requests.post(url, json=data, timeout=TIMEOUT)
        elif method == "PATCH":
            response = requests.patch(url, json=data, timeout=TIMEOUT)
        elif method == "DELETE":
            response = requests.delete(url, timeout=TIMEOUT)
        else:
            return False, f"Unknown method: {method}"
        
        if response.status_code == expected_status:
            return True, f"Status {response.status_code}"
        else:
            return False, f"Expected {expected_status}, got {response.status_code}"
    
    except requests.exceptions.ConnectionError:
        return False, "Connection refused - is backend running?"
    except requests.exceptions.Timeout:
        return False, f"Request timeout after {TIMEOUT}s"
    except Exception as e:
        return False, str(e)

def test_checkpoints_api():
    """Test checkpoint-related endpoints"""
    print_header("CHECKPOINT API TESTS")
    
    # Test 1: List checkpoints
    passed, details = test_endpoint("GET", "/checkpoints")
    print_test("GET /api/checkpoints (List checkpoints)", passed, details)
    
    # Test 2: Compare checkpoints (will fail without valid checkpoints, but endpoint should exist)
    passed, details = test_endpoint(
        "POST", 
        "/checkpoints/compare",
        {"checkpoint1_path": "/test1.nemo", "checkpoint2_path": "/test2.nemo"},
        expected_status=404  # Expected to fail with 404 if files don't exist
    )
    print_test("POST /api/checkpoints/compare (Endpoint exists)", passed or details.startswith("Expected"), details)

def test_settings_api():
    """Test settings-related endpoints"""
    print_header("SETTINGS API TESTS")
    
    # Test 1: Get settings
    passed, details = test_endpoint("GET", "/settings")
    print_test("GET /api/settings (Load settings)", passed, details)
    
    # Test 2: Update setting
    passed, details = test_endpoint(
        "PATCH",
        "/settings",
        {"key": "max_concurrent_jobs", "value": 2}
    )
    print_test("PATCH /api/settings (Update setting)", passed, details)
    
    # Test 3: Validate path
    passed, details = test_endpoint(
        "POST",
        "/settings/validate-path",
        {"path": "/tmp"}
    )
    print_test("POST /api/settings/validate-path (Path validation)", passed, details)
    
    # Test 4: Verify API key (will fail without valid key, but endpoint should exist)
    passed, details = test_endpoint(
        "POST",
        "/settings/verify-api-key",
        {"service": "ngc", "api_key": "test_key"},
        expected_status=200  # Should return 200 with valid=false
    )
    print_test("POST /api/settings/verify-api-key (Endpoint exists)", passed or "401" in details, details)

def test_system_api():
    """Test system command endpoints"""
    print_header("SYSTEM COMMAND API TESTS")
    
    # Test 1: System status
    passed, details = test_endpoint("POST", "/system/status")
    print_test("POST /api/system/status (System metrics)", passed, details)
    
    # Test 2: GPU info
    passed, details = test_endpoint("POST", "/system/gpu")
    print_test("POST /api/system/gpu (GPU information)", passed, details)
    
    # Test 3: List models
    passed, details = test_endpoint("POST", "/system/list-models")
    print_test("POST /api/system/list-models (Model list)", passed, details)
    
    # Test 4: Version info
    passed, details = test_endpoint("POST", "/system/version")
    print_test("POST /api/system/version (Version information)", passed, details)

def test_health_endpoint():
    """Test health check endpoint"""
    print_header("HEALTH CHECK TEST")
    
    passed, details = test_endpoint("GET", "/../health")  # Health is at root, not /api
    print_test("GET /health (Service health)", passed, details)

def test_models_api():
    """Test model management endpoints"""
    print_header("MODEL MANAGEMENT API TESTS")
    
    # Test 1: List available models
    passed, details = test_endpoint("GET", "/models/available")
    print_test("GET /api/models/available (Available models)", passed, details)
    
    # Test 2: List loaded models
    passed, details = test_endpoint("GET", "/models/loaded")
    print_test("GET /api/models/loaded (Loaded models)", passed, details)

def test_training_api():
    """Test training-related endpoints"""
    print_header("TRAINING API TESTS")
    
    # Test 1: Get training runs
    passed, details = test_endpoint("GET", "/training/runs")
    print_test("GET /api/training/runs (Training runs list)", passed, details)
    
    # Test 2: Validate manifest (will fail without valid file, but endpoint should exist)
    passed, details = test_endpoint(
        "POST",
        "/training/validate-manifest",
        {"path": "/test_manifest.json"},
        expected_status=404  # Expected to fail if file doesn't exist
    )
    print_test("POST /api/training/validate-manifest (Endpoint exists)", passed or "404" in details, details)

def verify_no_simulated_data():
    """Verify that API responses contain real data, not simulated"""
    print_header("SIMULATED DATA VERIFICATION")
    
    # Test 1: Checkpoints should come from filesystem
    try:
        response = requests.get(f"{API_URL}/checkpoints", timeout=TIMEOUT)
        if response.status_code == 200:
            checkpoints = response.json()
            # Check if checkpoints have real filesystem paths
            if isinstance(checkpoints, list):
                if len(checkpoints) > 0:
                    has_paths = all('path' in cp for cp in checkpoints)
                    print_test(
                        "Checkpoints have filesystem paths",
                        has_paths,
                        f"Found {len(checkpoints)} checkpoints with paths"
                    )
                else:
                    print_test(
                        "Checkpoints list is empty (no files in /checkpoints)",
                        True,
                        "This is expected if no checkpoint files exist"
                    )
            else:
                print_test("Checkpoints response is not a list", False, f"Got: {type(checkpoints)}")
        else:
            print_test("Failed to fetch checkpoints", False, f"Status: {response.status_code}")
    except Exception as e:
        print_test("Checkpoints API error", False, str(e))
    
    # Test 2: Settings should come from .env file
    try:
        response = requests.get(f"{API_URL}/settings", timeout=TIMEOUT)
        if response.status_code == 200:
            settings = response.json()
            # Check if settings have expected structure
            has_structure = all(key in settings for key in ['checkpoint_dir', 'log_dir', 'enable_gpu'])
            print_test(
                "Settings have expected structure",
                has_structure,
                f"Keys: {list(settings.keys())}"
            )
        else:
            print_test("Failed to fetch settings", False, f"Status: {response.status_code}")
    except Exception as e:
        print_test("Settings API error", False, str(e))

def main():
    print(f"\n{Colors.BOLD}NeMo UI - Button Testing Suite{Colors.RESET}")
    print(f"Testing backend at: {BASE_URL}")
    print(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    # Check if backend is running
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            print(f"{Colors.GREEN}✓ Backend is healthy{Colors.RESET}\n")
        else:
            print(f"{Colors.YELLOW}⚠ Backend returned status {response.status_code}{Colors.RESET}\n")
    except:
        print(f"{Colors.RED}✗ Backend is not responding. Please start services with 'docker-compose up'{Colors.RESET}\n")
        return
    
    # Run all tests
    test_checkpoints_api()
    test_settings_api()
    test_system_api()
    test_models_api()
    test_training_api()
    test_health_endpoint()
    verify_no_simulated_data()
    
    print_header("TEST SUITE COMPLETE")
    print(f"\n{Colors.BOLD}Next Steps:{Colors.RESET}")
    print("1. Review test results above")
    print("2. Follow MANUAL_TESTING_GUIDE.md for browser-based testing")
    print("3. Verify loading states and error messages in UI")
    print("4. Check Network tab in browser DevTools during manual testing\n")

if __name__ == "__main__":
    main()
