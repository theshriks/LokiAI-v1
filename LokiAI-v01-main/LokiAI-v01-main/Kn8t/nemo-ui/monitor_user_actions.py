#!/usr/bin/env python3
"""
Real-time User Action Monitor for NeMo UI
Captures every frontend click, API call, and user interaction with detailed logging.
"""

import subprocess
import re
import json
from datetime import datetime
from collections import defaultdict
import sys

class ActionMonitor:
    def __init__(self):
        self.action_count = defaultdict(int)
        self.session_start = datetime.now()
        
    def parse_log_line(self, line: str) -> dict:
        """Parse a log line and extract action information."""
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        
        # Parse nginx access logs (format: IP - - [timestamp] "METHOD /path HTTP/1.1" status size)
        nginx_pattern = r'(\d+\.\d+\.\d+\.\d+).*?"(\w+)\s+(/[^\s]*)\s+HTTP/[\d.]+" (\d+)'
        nginx_match = re.search(nginx_pattern, line)
        if nginx_match:
            ip, method, path, status = nginx_match.groups()
            return {
                'timestamp': timestamp,
                'type': 'HTTP_REQUEST',
                'method': method,
                'path': path,
                'status': status,
                'source': 'nginx'
            }
        
        # Parse FastAPI/Uvicorn logs
        fastapi_pattern = r'"(\w+)\s+(/[^\s]*)\s+HTTP/[\d.]+" (\d+)'
        fastapi_match = re.search(fastapi_pattern, line)
        if fastapi_match:
            method, path, status = fastapi_match.groups()
            return {
                'timestamp': timestamp,
                'type': 'API_CALL',
                'method': method,
                'path': path,
                'status': status,
                'source': 'backend'
            }
        
        # Parse INFO/ERROR/WARNING logs
        log_level_pattern = r'(INFO|ERROR|WARNING|DEBUG):\s+(.+)'
        log_match = re.search(log_level_pattern, line)
        if log_match:
            level, message = log_match.groups()
            return {
                'timestamp': timestamp,
                'type': 'LOG',
                'level': level,
                'message': message.strip(),
                'source': 'backend'
            }
        
        return None
    
    def format_action(self, action: dict) -> str:
        """Format action for display."""
        if not action:
            return None
            
        timestamp = action['timestamp']
        
        if action['type'] == 'HTTP_REQUEST':
            method = action['method']
            path = action['path']
            status = action['status']
            status_color = '✓' if status.startswith('2') else '✗' if status.startswith(('4', '5')) else '•'
            
            # Categorize the action
            if path.startswith('/api/'):
                category = self.categorize_api_call(path, method)
                self.action_count[category] += 1
                return f"[{timestamp}] {status_color} {method:6} {path:50} [{status}] → {category}"
            elif path.startswith('/assets/') or path.endswith(('.js', '.css', '.png', '.svg', '.ico')):
                return None  # Skip static assets
            else:
                self.action_count['PAGE_VIEW'] += 1
                return f"[{timestamp}] {status_color} {method:6} {path:50} [{status}] → PAGE_VIEW"
        
        elif action['type'] == 'API_CALL':
            method = action['method']
            path = action['path']
            status = action['status']
            status_color = '✓' if status.startswith('2') else '✗' if status.startswith(('4', '5')) else '•'
            category = self.categorize_api_call(path, method)
            self.action_count[category] += 1
            return f"[{timestamp}] {status_color} {method:6} {path:50} [{status}] → {category}"
        
        elif action['type'] == 'LOG':
            level = action['level']
            message = action['message']
            if 'started' in message.lower() or 'listening' in message.lower():
                return f"[{timestamp}] ℹ {level:7} {message}"
            return None  # Skip routine logs
        
        return None
    
    def categorize_api_call(self, path: str, method: str) -> str:
        """Categorize API calls into user actions."""
        # Health checks
        if '/health' in path:
            return 'HEALTH_CHECK'
        
        # System monitoring
        if '/api/system/status' in path:
            return 'SYSTEM_STATUS_CHECK'
        if '/api/system/gpu' in path:
            return 'GPU_STATUS_CHECK'
        
        # Settings
        if '/api/settings' in path:
            if method == 'GET':
                return 'SETTINGS_VIEW'
            elif method in ('POST', 'PUT', 'PATCH'):
                return 'SETTINGS_UPDATE'
        
        # Checkpoints
        if '/api/checkpoints' in path:
            if method == 'GET':
                return 'CHECKPOINT_LIST'
            elif method == 'DELETE':
                return 'CHECKPOINT_DELETE'
            elif method == 'POST' and 'download' in path:
                return 'CHECKPOINT_DOWNLOAD'
        
        # Models
        if '/api/models' in path:
            if method == 'GET':
                return 'MODEL_LIST'
            elif method == 'POST':
                return 'MODEL_CREATE'
        
        # Training
        if '/api/training' in path or '/api/jobs' in path:
            if method == 'POST' and 'start' in path:
                return 'TRAINING_START'
            elif method == 'POST' and 'stop' in path:
                return 'TRAINING_STOP'
            elif method == 'GET' and 'status' in path:
                return 'TRAINING_STATUS_CHECK'
            elif method == 'GET':
                return 'TRAINING_JOB_LIST'
        
        # Inference
        if '/api/inference' in path:
            if method == 'POST':
                return 'INFERENCE_RUN'
            elif method == 'GET':
                return 'INFERENCE_STATUS'
        
        # Logs
        if '/api/logs' in path:
            return 'LOG_VIEW'
        
        return 'API_CALL'
    
    def print_summary(self):
        """Print session summary."""
        duration = (datetime.now() - self.session_start).total_seconds()
        print("\n" + "="*80)
        print(f"SESSION SUMMARY (Duration: {duration:.1f}s)")
        print("="*80)
        
        if self.action_count:
            print("\nUser Actions:")
            for action, count in sorted(self.action_count.items(), key=lambda x: x[1], reverse=True):
                print(f"  {action:30} {count:5} times")
        else:
            print("\nNo user actions detected.")
        
        print("="*80 + "\n")
    
    def monitor(self):
        """Start monitoring all services."""
        print("="*80)
        print("NeMo UI - Real-Time User Action Monitor")
        print("="*80)
        print(f"Started at: {self.session_start.strftime('%Y-%m-%d %H:%M:%S')}")
        print("Monitoring: Backend API calls, Frontend requests, User interactions")
        print("Press Ctrl+C to stop and view summary")
        print("="*80 + "\n")
        
        try:
            # Follow logs from all services
            process = subprocess.Popen(
                ['docker', 'compose', 'logs', '-f', '--tail=0', 'backend', 'nginx'],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                cwd='.'
            )
            
            for line in process.stdout:
                line = line.strip()
                if not line:
                    continue
                
                action = self.parse_log_line(line)
                formatted = self.format_action(action)
                
                if formatted:
                    print(formatted)
                    sys.stdout.flush()
        
        except KeyboardInterrupt:
            print("\n\nStopping monitor...")
            process.terminate()
            self.print_summary()
        except Exception as e:
            print(f"\nError: {e}")
            self.print_summary()

if __name__ == '__main__':
    monitor = ActionMonitor()
    monitor.monitor()
