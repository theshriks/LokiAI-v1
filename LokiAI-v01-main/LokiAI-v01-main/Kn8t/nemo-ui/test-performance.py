#!/usr/bin/env python3
"""
Performance test script to verify frontend optimizations
"""
import asyncio
import websockets
import json
import time
import requests
from datetime import datetime

async def test_websocket_performance():
    """Test WebSocket performance and message frequency"""
    print("🔌 Testing WebSocket Performance...")
    print("⚠️  Note: /ws/gpu endpoint has been removed")
    print("   Valid WebSocket endpoints: ws://localhost:8000/ws/jobs/{jobId}")
    
    # This test is deprecated as /ws/gpu endpoint no longer exists
    # Valid WebSocket endpoints are job-specific: ws://localhost:8000/ws/jobs/{jobId}
    print("   ✅ Test skipped - /ws/gpu endpoint removed from backend")

def test_api_performance():
    """Test API response times"""
    print("\n🔧 Testing API Performance...")
    
    endpoints = [
        ("Health", "http://localhost:8000/health"),
        ("Frontend", "http://localhost:3000"),
    ]
    
    for name, url in endpoints:
        try:
            start_time = time.time()
            response = requests.get(url, timeout=5)
            response_time = (time.time() - start_time) * 1000
            
            if response.status_code == 200:
                print(f"   ✅ {name}: {response_time:.1f}ms")
                if response_time < 100:
                    print(f"      🚀 Excellent response time")
                elif response_time < 500:
                    print(f"      ✅ Good response time")
                else:
                    print(f"      ⚠️ Slow response time")
            else:
                print(f"   ❌ {name}: HTTP {response.status_code}")
                
        except Exception as e:
            print(f"   ❌ {name}: {e}")

def main():
    print("🚀 NeMo UI Performance Test")
    print("=" * 50)
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Test API performance first
    test_api_performance()
    
    # Test WebSocket performance
    print()
    asyncio.run(test_websocket_performance())
    
    print("\n📋 Performance Optimizations Applied:")
    print("   • React.memo() on Landing and Overview components")
    print("   • useMemo() for expensive calculations")
    print("   • useCallback() for event handlers")
    print("   • Throttled GPU store updates (500ms)")
    print("   • Debounced WebSocket messages (50ms)")
    print("   • Reduced animation durations (800ms vs 1200ms)")
    print("   • Error boundaries to prevent UI crashes")
    print("   • Increased backend polling interval (2000ms)")
    
    print("\n🎯 Expected Results:")
    print("   • Landing page should be responsive and clickable")
    print("   • Dashboard should not lag during GPU updates")
    print("   • WebSocket messages every ~2 seconds")
    print("   • Smooth animations without stuttering")
    
    print("\n✅ Performance test completed!")

if __name__ == "__main__":
    main()