#!/usr/bin/env python3
"""
NeMo UI Live Dashboard - Real-time monitoring dashboard
Shows everything happening in the application
"""

import asyncio
import websockets
import requests
import json
import time
import threading
from datetime import datetime
from collections import deque, defaultdict
import sys
import os

class LiveDashboard:
    def __init__(self):
        self.backend_url = "http://localhost:8000"
        self.frontend_url = "http://localhost:3000"
        # Note: /ws/gpu endpoint has been removed
        # Valid WebSocket endpoints are job-specific: ws://localhost:8000/ws/jobs/{jobId}
        
        # Data storage
        self.gpu_data = deque(maxlen=50)  # Last 50 GPU readings
        self.health_data = deque(maxlen=20)  # Last 20 health checks
        self.activity_log = deque(maxlen=100)  # Last 100 activities
        
        # Statistics
        self.stats = {
            'start_time': time.time(),
            'websocket_messages': 0,
            'health_checks': 0,
            'frontend_requests': 0,
            'errors': 0,
            'websocket_connected': False,
            'backend_status': 'Unknown',
            'frontend_status': 'Unknown'
        }
        
        self.running = True
        
    def clear_screen(self):
        """Clear terminal screen"""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def add_activity(self, component, action, status, details=None):
        """Add activity to log"""
        self.activity_log.append({
            'timestamp': datetime.now(),
            'component': component,
            'action': action,
            'status': status,
            'details': details or {}
        })
    
    async def monitor_websocket(self):
        """Monitor WebSocket connection"""
        self.add_activity('WebSocket', 'Monitoring Disabled', 'WARNING', {
            'reason': '/ws/gpu endpoint removed',
            'valid_endpoints': 'ws://localhost:8000/ws/jobs/{jobId}'
        })
        
        # This monitoring is deprecated as /ws/gpu endpoint no longer exists
        # Valid WebSocket endpoints are job-specific: ws://localhost:8000/ws/jobs/{jobId}
        while self.running:
            await asyncio.sleep(10)
    
    def monitor_health(self):
        """Monitor health endpoint"""
        while self.running:
            try:
                start_time = time.time()
                response = requests.get(f"{self.backend_url}/api/health", timeout=5)
                response_time = (time.time() - start_time) * 1000
                
                self.stats['health_checks'] += 1
                
                if response.status_code == 200:
                    data = response.json()
                    self.stats['backend_status'] = 'Online'
                    self.health_data.append({
                        'timestamp': datetime.now(),
                        'response_time': response_time,
                        'data': data
                    })
                    
                    self.add_activity('Backend', 'Health Check', 'SUCCESS', {
                        'response_time': f"{response_time:.1f}ms",
                        'nemo_version': data.get('nemo_version'),
                        'gpu_count': data.get('gpu_count')
                    })
                else:
                    self.stats['backend_status'] = 'Error'
                    self.stats['errors'] += 1
                    self.add_activity('Backend', 'Health Check', 'ERROR', {
                        'status_code': response.status_code
                    })
                    
            except Exception as e:
                self.stats['backend_status'] = 'Offline'
                self.stats['errors'] += 1
                self.add_activity('Backend', 'Health Check', 'ERROR', {'error': str(e)})
            
            time.sleep(15)  # Check every 15 seconds
    
    def monitor_frontend(self):
        """Monitor frontend"""
        while self.running:
            try:
                start_time = time.time()
                response = requests.get(self.frontend_url, timeout=5)
                response_time = (time.time() - start_time) * 1000
                
                self.stats['frontend_requests'] += 1
                
                if response.status_code == 200:
                    self.stats['frontend_status'] = 'Online'
                    self.add_activity('Frontend', 'Access Check', 'SUCCESS', {
                        'response_time': f"{response_time:.1f}ms",
                        'content_size': f"{len(response.content):,} bytes"
                    })
                else:
                    self.stats['frontend_status'] = 'Error'
                    self.stats['errors'] += 1
                    self.add_activity('Frontend', 'Access Check', 'ERROR', {
                        'status_code': response.status_code
                    })
                    
            except Exception as e:
                self.stats['frontend_status'] = 'Offline'
                self.stats['errors'] += 1
                self.add_activity('Frontend', 'Access Check', 'ERROR', {'error': str(e)})
            
            time.sleep(20)  # Check every 20 seconds
    
    def render_dashboard(self):
        """Render the live dashboard"""
        while self.running:
            try:
                self.clear_screen()
                
                # Header
                print("🚀 NeMo UI Live Dashboard")
                print("=" * 80)
                
                # System Status
                uptime = time.time() - self.stats['start_time']
                uptime_str = f"{int(uptime//3600)}h {int((uptime%3600)//60)}m {int(uptime%60)}s"
                
                print(f"⏱️  Uptime: {uptime_str}")
                print(f"🔗 Backend: {self.stats['backend_status']} | Frontend: {self.stats['frontend_status']} | WebSocket: {'Connected' if self.stats['websocket_connected'] else 'Disconnected'}")
                print()
                
                # Statistics
                print("📊 Statistics:")
                print(f"   Health Checks: {self.stats['health_checks']}")
                print(f"   WebSocket Messages: {self.stats['websocket_messages']}")
                print(f"   Frontend Requests: {self.stats['frontend_requests']}")
                print(f"   Total Errors: {self.stats['errors']}")
                print()
                
                # Latest GPU Data
                if self.gpu_data:
                    latest_gpu = self.gpu_data[-1]
                    gpu_info = latest_gpu['data']
                    
                    print("🎯 Latest GPU Data:")
                    print(f"   Timestamp: {latest_gpu['timestamp'].strftime('%H:%M:%S')}")
                    print(f"   GPU Count: {len(gpu_info.get('gpus', []))}")
                    print(f"   Dev Mode: {gpu_info.get('dev_mode', False)}")
                    
                    if gpu_info.get('gpus'):
                        print("   GPU Utilization:")
                        for i, gpu in enumerate(gpu_info['gpus'][:4]):  # Show first 4 GPUs
                            util = gpu.get('utilization_pct', 0)
                            temp = gpu.get('temperature_c', 0)
                            power = gpu.get('power_draw_w', 0)
                            bar_length = int(util / 5)  # Scale to 20 chars max
                            bar = "█" * bar_length + "░" * (20 - bar_length)
                            print(f"     GPU {i}: {bar} {util:5.1f}% | {temp:4.1f}°C | {power:5.0f}W")
                    print()
                
                # Latest Health Data
                if self.health_data:
                    latest_health = self.health_data[-1]
                    health_info = latest_health['data']
                    
                    print("🏥 Latest Health Check:")
                    print(f"   Timestamp: {latest_health['timestamp'].strftime('%H:%M:%S')}")
                    print(f"   Response Time: {latest_health['response_time']:.1f}ms")
                    print(f"   NeMo Version: {health_info.get('nemo_version')}")
                    print(f"   PyTorch Version: {health_info.get('torch_version')}")
                    print(f"   CUDA Available: {health_info.get('cuda_available')}")
                    print(f"   GPU Count: {health_info.get('gpu_count')}")
                    print()
                
                # Recent Activity Log
                print("📋 Recent Activity (Last 10):")
                recent_activities = list(self.activity_log)[-10:]
                for activity in recent_activities:
                    timestamp = activity['timestamp'].strftime('%H:%M:%S')
                    component = activity['component']
                    action = activity['action']
                    status = activity['status']
                    
                    status_icon = {
                        'SUCCESS': '✅',
                        'WARNING': '⚠️',
                        'ERROR': '❌'
                    }.get(status, '📝')
                    
                    details_str = ""
                    if activity['details']:
                        details_list = [f"{k}={v}" for k, v in activity['details'].items()]
                        details_str = f" ({', '.join(details_list)})"
                    
                    print(f"   {timestamp} {status_icon} {component:<10} {action}{details_str}")
                
                print()
                print("Press Ctrl+C to stop monitoring...")
                
                time.sleep(2)  # Update every 2 seconds
                
            except Exception as e:
                print(f"Dashboard render error: {e}")
                time.sleep(5)
    
    async def run(self):
        """Run the dashboard"""
        # Start monitoring tasks
        
        # WebSocket monitoring (async)
        websocket_task = asyncio.create_task(self.monitor_websocket())
        
        # Health monitoring (thread)
        health_thread = threading.Thread(target=self.monitor_health, daemon=True)
        health_thread.start()
        
        # Frontend monitoring (thread)
        frontend_thread = threading.Thread(target=self.monitor_frontend, daemon=True)
        frontend_thread.start()
        
        # Dashboard rendering (thread)
        dashboard_thread = threading.Thread(target=self.render_dashboard, daemon=True)
        dashboard_thread.start()
        
        try:
            await websocket_task
        except KeyboardInterrupt:
            self.running = False
            print("\n🛑 Dashboard stopped by user")

def main():
    dashboard = LiveDashboard()
    
    try:
        asyncio.run(dashboard.run())
    except KeyboardInterrupt:
        print("\nDashboard stopped")
    except Exception as e:
        print(f"Dashboard error: {e}")

if __name__ == "__main__":
    main()