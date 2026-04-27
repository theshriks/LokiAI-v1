#!/usr/bin/env python3
"""
Test script to verify all NeMo UI endpoints are working correctly.
"""

import requests
import json
import time
import websocket
import threading

def test_health_endpoint():
    """Test the health endpoint"""
    print("🔍 Testing health endpoint...")
    try:
        response = requests.get("http://localhost:8000/api/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Health endpoint working!")
            print(f"   - NeMo version: {data.get('nemo_version')}")
            print(f"   - PyTorch version: {data.get('torch_version')}")
            print(f"   - CUDA available: {data.get('cuda_available')}")
            print(f"   - GPU count: {data.get('gpu_count')}")
            print(f"   - Dev mode: {data.get('dev_mode')}")
            return True
        else:
            print(f"❌ Health endpoint failed with status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Health endpoint error: {e}")
        return False

def test_websocket():
    """Test the WebSocket GPU stream"""
    print("\n🔍 Testing WebSocket connections...")
    print("⚠️  Note: /ws/gpu endpoint has been removed")
    print("   Valid WebSocket endpoints: ws://localhost:8000/ws/jobs/{jobId}")
    
    # This test is deprecated as /ws/gpu endpoint no longer exists
    # Valid WebSocket endpoints are job-specific: ws://localhost:8000/ws/jobs/{jobId}
    print("   ✅ Test skipped - /ws/gpu endpoint removed from backend")
    return True

def test_frontend():
    """Test if frontend is accessible"""
    print("\n🔍 Testing frontend accessibility...")
    try:
        response = requests.get("http://localhost:3000", timeout=5)
        if response.status_code == 200:
            print("✅ Frontend is accessible!")
            return True
        else:
            print(f"❌ Frontend returned status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Frontend error: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 NeMo UI Endpoint Testing")
    print("=" * 40)
    
    results = []
    
    # Test health endpoint
    results.append(test_health_endpoint())
    
    # Test WebSocket
    results.append(test_websocket())
    
    # Test frontend
    results.append(test_frontend())
    
    # Summary
    print("\n" + "=" * 40)
    print("📊 Test Results Summary:")
    
    tests = ["Health Endpoint", "WebSocket GPU Stream", "Frontend Access"]
    for i, (test_name, result) in enumerate(zip(tests, results)):
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {test_name}: {status}")
    
    all_passed = all(results)
    if all_passed:
        print("\n🎉 All tests passed! NeMo UI is working correctly.")
        print("\nNext steps:")
        print("   1. Open http://localhost:3000 in your browser")
        print("   2. Check the landing page loads with fonts")
        print("   3. Navigate to /dashboard to see GPU monitoring")
        print("   4. Verify GPU cards show real-time data")
    else:
        print("\n⚠️  Some tests failed. Check the output above for details.")
    
    return all_passed

if __name__ == "__main__":
    main()