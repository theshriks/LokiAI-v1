#!/usr/bin/env python3
"""
NeMo UI Log Viewer - Shows real-time logs from both backend and frontend
"""

import subprocess
import threading
import time
import sys
import os
from datetime import datetime

class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

class LogViewer:
    def __init__(self):
        self.running = True
        
    def log_with_prefix(self, prefix, color, line):
        """Add colored prefix to log line"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        if line.strip():
            print(f"{Colors.BOLD}[{timestamp}]{Colors.ENDC} {color}{prefix:<12}{Colors.ENDC} {line.rstrip()}")
    
    def monitor_backend_logs(self):
        """Monitor backend uvicorn logs"""
        try:
            # Try to get logs from the running backend process
            process = subprocess.Popen(
                ['python', 'main.py'],
                cwd='backend',
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1
            )
            
            self.log_with_prefix("BACKEND", Colors.BLUE, "🚀 Backend process started")
            
            while self.running and process.poll() is None:
                line = process.stdout.readline()
                if line:
                    self.log_with_prefix("BACKEND", Colors.BLUE, line)
                    
        except Exception as e:
            self.log_with_prefix("BACKEND", Colors.RED, f"❌ Error monitoring backend: {e}")
    
    def monitor_frontend_logs(self):
        """Monitor frontend Vite logs"""
        try:
            process = subprocess.Popen(
                ['npm', 'run', 'dev'],
                cwd='frontend',
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1
            )
            
            self.log_with_prefix("FRONTEND", Colors.CYAN, "🌐 Frontend process started")
            
            while self.running and process.poll() is None:
                line = process.stdout.readline()
                if line:
                    # Filter out some verbose Vite messages
                    if not any(skip in line.lower() for skip in ['hmr', 'update', 'connected']):
                        self.log_with_prefix("FRONTEND", Colors.CYAN, line)
                    
        except Exception as e:
            self.log_with_prefix("FRONTEND", Colors.RED, f"❌ Error monitoring frontend: {e}")
    
    def monitor_system_activity(self):
        """Monitor system-level activity"""
        while self.running:
            try:
                # Check if processes are running
                backend_running = self.check_port(8000)
                frontend_running = self.check_port(3000)
                
                status_msg = f"Backend: {'✅' if backend_running else '❌'} | Frontend: {'✅' if frontend_running else '❌'}"
                self.log_with_prefix("SYSTEM", Colors.GREEN, f"📊 Status: {status_msg}")
                
                time.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                self.log_with_prefix("SYSTEM", Colors.RED, f"❌ System monitor error: {e}")
                time.sleep(10)
    
    def check_port(self, port):
        """Check if a port is in use"""
        try:
            import socket
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                result = s.connect_ex(('localhost', port))
                return result == 0
        except:
            return False
    
    def simulate_user_activity(self):
        """Simulate user interactions to generate logs"""
        import requests
        
        time.sleep(10)  # Wait for services to start
        
        while self.running:
            try:
                # Health check
                response = requests.get("http://localhost:8000/api/health", timeout=2)
                if response.status_code == 200:
                    self.log_with_prefix("USER", Colors.YELLOW, "🔍 Health check performed")
                
                time.sleep(20)
                
                # Frontend access
                response = requests.get("http://localhost:3000", timeout=2)
                if response.status_code == 200:
                    self.log_with_prefix("USER", Colors.YELLOW, "🌐 Frontend page accessed")
                
                time.sleep(25)
                
            except Exception as e:
                self.log_with_prefix("USER", Colors.YELLOW, f"⚠️ User simulation error: {e}")
                time.sleep(30)
    
    def print_header(self):
        """Print header"""
        print(f"\n{Colors.BOLD}{Colors.HEADER}{'='*80}{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.HEADER}📋 NeMo UI Live Log Viewer{Colors.ENDC}")
        print(f"{Colors.BOLD}{Colors.HEADER}{'='*80}{Colors.ENDC}")
        print(f"{Colors.CYAN}Monitoring:{Colors.ENDC} Backend (port 8000) + Frontend (port 3000)")
        print(f"{Colors.YELLOW}Press Ctrl+C to stop{Colors.ENDC}\n")
    
    def run(self):
        """Start log monitoring"""
        self.print_header()
        
        # Start monitoring threads
        threads = []
        
        # Backend logs
        backend_thread = threading.Thread(target=self.monitor_backend_logs, daemon=True)
        backend_thread.start()
        threads.append(backend_thread)
        
        # Frontend logs  
        frontend_thread = threading.Thread(target=self.monitor_frontend_logs, daemon=True)
        frontend_thread.start()
        threads.append(frontend_thread)
        
        # System monitoring
        system_thread = threading.Thread(target=self.monitor_system_activity, daemon=True)
        system_thread.start()
        threads.append(system_thread)
        
        # User activity simulation
        user_thread = threading.Thread(target=self.simulate_user_activity, daemon=True)
        user_thread.start()
        threads.append(user_thread)
        
        try:
            # Keep main thread alive
            while self.running:
                time.sleep(1)
                
        except KeyboardInterrupt:
            self.log_with_prefix("SYSTEM", Colors.GREEN, "🛑 Log viewer stopped by user")
            self.running = False
            
        print(f"\n{Colors.BOLD}{Colors.GREEN}✅ Log viewing session completed{Colors.ENDC}\n")

def main():
    viewer = LogViewer()
    viewer.run()

if __name__ == "__main__":
    main()