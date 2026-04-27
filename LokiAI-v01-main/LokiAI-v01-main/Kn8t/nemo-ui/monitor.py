#!/usr/bin/env python3
"""
Real-time NeMo UI Application Monitor
Shows live activity from both frontend and backend services
"""

import asyncio
import websockets
import requests
import json
import time
import threading
from datetime import datetime
from collections import defaultdict
import sys
import os

class Colors:
    """ANSI color codes for terminal output"""
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

class NeMoUIMonitor:
    def __init__(self):
        self.backend_url = "http://localhost:8000"
        self.frontend_url = "http://localhost:3000"
        # Note: /ws/gpu endpoint has been removed
        # Valid WebSocket endpoints are job-specific: ws://localhost:8000/ws/jobs/{jobId}
        
        # Statistics
        self.stats = {
            'health_checks': 0,
            'websocket_messages': 0,
            'frontend_requests': 0,
            'errors': 0,
            'start_time': time.time()
        }
        
        # GPU data tracking
        self.gpu_history = defaultdict(list)
        self.last_gpu_data = None
        
        # Running flags
        self.running = True
        
    def log(self, level, component, message, data=None):
        """Formatted logging with colors and timestamps"""
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        
        colors = {
            'INFO': Colors.GREEN,
            'WARN': Colors.YELLOW,
            'ERROR': Colors.RED,
            'DEBUG': Colors.CYAN,
            'SUCCESS': Colors.BLUE
        }
        
        color = colors.get(level, Colors.ENDC)
        
        # Component colors
        comp_colors = {
            'BACKEND': Colors.BLUE,
            'FRONTEND': Colors.CYAN,
            'WEBSOCKET': Colors.GREEN,
            'HEALTH': Colors.YELLOW,
            'MONITOR': Colors.HEADER
        }
        
        comp_color = comp_colors.get(component, Colors.ENDC)
        
        print(f"{Colors.BOLD}[{timestamp}]{Colors.ENDC} "
              f"{color}{level:<7}{Colors.ENDC} "
              f"{comp_color}{component:<10}{Colors.ENDC} "
              f"{message}")
        
        if data:
            # Pretty print JSON data with indentation
            if isinstance(data, dict):
                for key, value in data.items():
                    print(f"{'':>20} {Colors.CYAN}{key}:{Colors.ENDC} {value}")
            else:
                print(f"{'':>20} {Colors.CYAN}Data:{Colors.ENDC} {data}")
    
    def check_services_status(self):
        """Check if both services are running"""
        self.log("INFO", "MONITOR", "🔍 Checking service status...")
        
        # Check backend
        try:
            response = requests.get(f"{self.backend_url}/api/health", timeout=2)
            if response.status_code == 200:
                self.log("SUCCESS", "BACKEND", "✅ Backend service is running")
                data = response.json()
                self.log("INFO", "BACKEND", "Backend configuration:", {
                    "NeMo Version": data.get('nemo_version'),
                    "Dev Mode": data.get('dev_mode'),
                    "GPU Count": data.get('gpu_count'),
                    "CUDA Available": data.get('cuda_available')
                })
            else:
                self.log("ERROR", "BACKEND", f"❌ Backend returned status {response.status_code}")
                return False
        except Exception as e:
            self.log("ERROR", "BACKEND", f"❌ Backend connection failed: {e}")
            return False
        
        # Check frontend
        try:
            response = requests.get(self.frontend_url, timeout=2)
            if response.status_code == 200:
                self.log("SUCCESS", "FRONTEND", "✅ Frontend service is running")
            else:
                self.log("ERROR", "FRONTEND", f"❌ Frontend returned status {response.status_code}")
                return False
        except Exception as e:
            self.log("ERROR", "FRONTEND", f"❌ Frontend connection failed: {e}")
            return False
        
        return True
    
    async def monitor_websocket(self):
        """Monitor WebSocket GPU stream"""
        self.log("INFO", "WEBSOCKET", "🔌 WebSocket monitoring disabled")
        self.log("INFO", "WEBSOCKET", "⚠️  /ws/gpu endpoint has been removed")
        self.log("INFO", "WEBSOCKET", "Valid WebSocket endpoints: ws://localhost:8000/ws/jobs/{jobId}")
        
        # This monitoring is deprecated as /ws/gpu endpoint no longer exists
        # Valid WebSocket endpoints are job-specific: ws://localhost:8000/ws/jobs/{jobId}
        while self.running:
            await asyncio.sleep(10)
    
    def monitor_health_endpoint(self):
        """Periodically check health endpoint"""
        self.log("INFO", "HEALTH", "🏥 Starting health monitor...")
        
        while self.running:
            try:
                start_time = time.time()
                response = requests.get(f"{self.backend_url}/api/health", timeout=5)
                response_time = (time.time() - start_time) * 1000
                
                self.stats['health_checks'] += 1
                
                if response.status_code == 200:
                    data = response.json()
                    self.log("SUCCESS", "HEALTH", f"✅ Health check #{self.stats['health_checks']}", {
                        "Response Time": f"{response_time:.1f}ms",
                        "Status": data.get('status'),
                        "GPU Count": data.get('gpu_count'),
                        "Dev Mode": data.get('dev_mode')
                    })
                else:
                    self.log("ERROR", "HEALTH", f"❌ Health check failed: {response.status_code}")
                    self.stats['errors'] += 1
                    
            except Exception as e:
                self.log("ERROR", "HEALTH", f"❌ Health check error: {e}")
                self.stats['errors'] += 1
            
            time.sleep(30)  # Check every 30 seconds
    
    def monitor_frontend_activity(self):
        """Monitor frontend by checking access logs and making periodic requests"""
        self.log("INFO", "FRONTEND", "🌐 Starting frontend monitor...")
        
        while self.running:
            try:
                # Test frontend accessibility
                start_time = time.time()
                response = requests.get(self.frontend_url, timeout=5)
                response_time = (time.time() - start_time) * 1000
                
                self.stats['frontend_requests'] += 1
                
                if response.status_code == 200:
                    content_length = len(response.content)
                    self.log("SUCCESS", "FRONTEND", f"✅ Frontend accessible", {
                        "Response Time": f"{response_time:.1f}ms",
                        "Content Size": f"{content_length:,} bytes",
                        "Request #": self.stats['frontend_requests']
                    })
                else:
                    self.log("ERROR", "FRONTEND", f"❌ Frontend error: {response.status_code}")
                    self.stats['errors'] += 1
                    
            except Exception as e:
                self.log("ERROR", "FRONTEND", f"❌ Frontend check error: {e}")
                self.stats['errors'] += 1
            
            time.sleep(45)  # Check every 45 seconds
    
    def print_statistics(self):
        """Print periodic statistics"""
        while self.running:
            time.sleep(60)  # Print stats every minute
            
            uptime = time.time() - self.stats['start_time']
            uptime_str = f"{int(uptime//60)}m {int(uptime%60)}s"
            
            self.log("INFO", "MONITOR", "📈 Statistics Summary", {
                "Uptime": uptime_str,
                "Health Checks": self.stats['health_checks'],
                "WebSocket Messages": self.stats['websocket_messages'],
                "Frontend Requests": self.stats['frontend_requests'],
                "Total Errors": self.stats['errors'],
                "Messages/min": f"{self.stats['websocket_messages']/(uptime/60):.1f}" if uptime > 0 else "0"
            })
            
            # GPU statistics
            if self.gpu_history:
                self.log("INFO", "MONITOR", "🎯 GPU Activity Summary")
                for gpu_id, history in self.gpu_history.items():
                    if history:
                        recent = history[-5:]  # Last 5 readings
                        avg_util = sum(r['utilization'] for r in recent) / len(recent)
                        avg_temp = sum(r['temperature'] for r in recent) / len(recent)
                        avg_power = sum(r['power'] for r in recent) / len(recent)
                        
                        print(f"{'':>20} {Colors.CYAN}GPU {gpu_id}:{Colors.ENDC} "
                              f"Util: {avg_util:.1f}%, Temp: {avg_temp:.1f}°C, Power: {avg_power:.0f}W")
    
    def print_header(self):
        """Print application header"""
        print(f"\n{Colors.BOLD}{Colors.HEADER}{'='*80}{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.HEADER}🚀 NeMo UI Real-Time Application Monitor{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.HEADER}{'='*80}{Colors.ENDC}")
        print(f"{Colors.CYAN}Backend URL:{Colors.ENDC} {self.backend_url}")
        print(f"{Colors.CYAN}Frontend URL:{Colors.ENDC} {self.frontend_url}")
        print(f"{Colors.YELLOW}Note: /ws/gpu endpoint removed - using job-specific WebSockets{Colors.ENDC}")
        print(f"{Colors.YELLOW}Press Ctrl+C to stop monitoring{Colors.ENDC}\n")
    
    async def run(self):
        """Main monitoring loop"""
        self.print_header()
        
        # Check initial service status
        if not self.check_services_status():
            self.log("ERROR", "MONITOR", "❌ Services not available. Please start backend and frontend first.")
            return
        
        self.log("INFO", "MONITOR", "🎬 Starting real-time monitoring...")
        
        # Start monitoring tasks
        tasks = []
        
        # WebSocket monitoring (async)
        tasks.append(asyncio.create_task(self.monitor_websocket()))
        
        # Health endpoint monitoring (thread)
        health_thread = threading.Thread(target=self.monitor_health_endpoint, daemon=True)
        health_thread.start()
        
        # Frontend monitoring (thread)
        frontend_thread = threading.Thread(target=self.monitor_frontend_activity, daemon=True)
        frontend_thread.start()
        
        # Statistics printing (thread)
        stats_thread = threading.Thread(target=self.print_statistics, daemon=True)
        stats_thread.start()
        
        try:
            # Wait for WebSocket task
            await asyncio.gather(*tasks)
        except KeyboardInterrupt:
            self.log("INFO", "MONITOR", "🛑 Monitoring stopped by user")
        except Exception as e:
            self.log("ERROR", "MONITOR", f"❌ Monitor error: {e}")
        finally:
            self.running = False
            
            # Final statistics
            uptime = time.time() - self.stats['start_time']
            self.log("INFO", "MONITOR", "📊 Final Statistics", {
                "Total Uptime": f"{int(uptime//60)}m {int(uptime%60)}s",
                "Health Checks": self.stats['health_checks'],
                "WebSocket Messages": self.stats['websocket_messages'],
                "Frontend Requests": self.stats['frontend_requests'],
                "Total Errors": self.stats['errors']
            })
            
            print(f"\n{Colors.BOLD}{Colors.GREEN}✅ Monitoring session completed{Colors.ENDC}\n")

def main():
    """Entry point"""
    monitor = NeMoUIMonitor()
    
    try:
        asyncio.run(monitor.run())
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Monitoring stopped by user{Colors.ENDC}")
    except Exception as e:
        print(f"\n{Colors.RED}Monitor error: {e}{Colors.ENDC}")

if __name__ == "__main__":
    main()