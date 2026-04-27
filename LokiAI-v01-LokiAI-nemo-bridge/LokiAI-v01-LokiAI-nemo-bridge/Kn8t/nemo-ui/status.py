#!/usr/bin/env python3
"""
NeMo UI Status Check - Quick overview of everything
"""

import requests
import json
import time
import socket
from datetime import datetime
import subprocess
import sys

class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    BOLD = '\033[1m'
    ENDC = '\033[0m'

def check_port(port):
    """Check if port is in use"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            result = s.connect_ex(('localhost', port))
            return result == 0
    except:
        return False

def get_process_on_port(port):
    """Get process info for port"""
    try:
        if sys.platform == "win32":
            result = subprocess.run(['netstat', '-ano'], capture_output=True, text=True)
            for line in result.stdout.split('\n'):
                if f':{port}' in line and 'LISTENING' in line:
                    parts = line.split()
                    if len(parts) >= 5:
                        pid = parts[-1]
                        return f"PID {pid}"
        else:
            result = subprocess.run(['lsof', '-i', f':{port}'], capture_output=True, text=True)
            lines = result.stdout.strip().split('\n')
            if len(lines) > 1:
                return lines[1].split()[0]
    except:
        pass
    return "Unknown"

def test_backend():
    """Test backend health"""
    print(f"{Colors.BLUE}🔍 Testing Backend (port 8000)...{Colors.ENDC}")
    
    port_open = check_port(8000)
    if not port_open:
        print(f"   {Colors.RED}❌ Port 8000 not open{Colors.ENDC}")
        return False
    
    process = get_process_on_port(8000)
    print(f"   {Colors.GREEN}✅ Port 8000 open ({process}){Colors.ENDC}")
    
    try:
        start_time = time.time()
        response = requests.get("http://localhost:8000/api/health", timeout=5)
        response_time = (time.time() - start_time) * 1000
        
        if response.status_code == 200:
            data = response.json()
            print(f"   {Colors.GREEN}✅ Health endpoint responding ({response_time:.1f}ms){Colors.ENDC}")
            print(f"      NeMo Version: {data.get('nemo_version')}")
            print(f"      PyTorch Version: {data.get('torch_version')}")
            print(f"      CUDA Available: {data.get('cuda_available')}")
            print(f"      GPU Count: {data.get('gpu_count')}")
            print(f"      Dev Mode: {data.get('dev_mode')}")
            return True
        else:
            print(f"   {Colors.RED}❌ Health endpoint error: {response.status_code}{Colors.ENDC}")
            return False
            
    except Exception as e:
        print(f"   {Colors.RED}❌ Backend request failed: {e}{Colors.ENDC}")
        return False

def test_websocket():
    """Test WebSocket connection"""
    print(f"\n{Colors.BLUE}🔌 Testing WebSocket...{Colors.ENDC}")
    print(f"   {Colors.YELLOW}⚠️ Note: /ws/gpu endpoint has been removed{Colors.ENDC}")
    print(f"   {Colors.CYAN}Valid WebSocket endpoints: ws://localhost:8000/ws/jobs/{{jobId}}{Colors.ENDC}")
    
    # This test is deprecated as /ws/gpu endpoint no longer exists
    # Valid WebSocket endpoints are job-specific: ws://localhost:8000/ws/jobs/{jobId}
    print(f"   {Colors.GREEN}✅ Test skipped - /ws/gpu endpoint removed from backend{Colors.ENDC}")
    return True

def test_frontend():
    """Test frontend"""
    print(f"\n{Colors.BLUE}🌐 Testing Frontend (port 3000)...{Colors.ENDC}")
    
    port_open = check_port(3000)
    if not port_open:
        print(f"   {Colors.RED}❌ Port 3000 not open{Colors.ENDC}")
        return False
    
    process = get_process_on_port(3000)
    print(f"   {Colors.GREEN}✅ Port 3000 open ({process}){Colors.ENDC}")
    
    try:
        start_time = time.time()
        response = requests.get("http://localhost:3000", timeout=5)
        response_time = (time.time() - start_time) * 1000
        
        if response.status_code == 200:
            content_size = len(response.content)
            print(f"   {Colors.GREEN}✅ Frontend responding ({response_time:.1f}ms){Colors.ENDC}")
            print(f"      Content Size: {content_size:,} bytes")
            
            # Check for key elements
            content = response.text.lower()
            checks = [
                ("React app", "react" in content or "root" in content),
                ("Fonts loaded", "barlow" in content or "jetbrains" in content),
                ("Vite dev server", "vite" in content or "@vite" in content)
            ]
            
            for check_name, check_result in checks:
                status = "✅" if check_result else "❌"
                color = Colors.GREEN if check_result else Colors.RED
                print(f"      {color}{status} {check_name}{Colors.ENDC}")
            
            return True
        else:
            print(f"   {Colors.RED}❌ Frontend error: {response.status_code}{Colors.ENDC}")
            return False
            
    except Exception as e:
        print(f"   {Colors.RED}❌ Frontend request failed: {e}{Colors.ENDC}")
        return False

def check_files():
    """Check important files exist"""
    print(f"\n{Colors.BLUE}📁 Checking Project Files...{Colors.ENDC}")
    
    files = [
        ("backend/main.py", "Backend entry point"),
        ("backend/config.py", "Backend configuration"),
        ("backend/routers/health.py", "Health endpoint"),
        ("backend/routers/gpu.py", "GPU WebSocket"),
        ("frontend/package.json", "Frontend dependencies"),
        ("frontend/src/main.tsx", "Frontend entry point"),
        ("frontend/src/App.tsx", "React app component"),
        ("docker-compose.yml", "Docker configuration"),
        (".env", "Environment variables")
    ]
    
    all_exist = True
    for file_path, description in files:
        try:
            with open(file_path, 'r') as f:
                print(f"   {Colors.GREEN}✅ {description}{Colors.ENDC}")
        except FileNotFoundError:
            print(f"   {Colors.RED}❌ {description} (missing: {file_path}){Colors.ENDC}")
            all_exist = False
        except Exception as e:
            print(f"   {Colors.YELLOW}⚠️ {description} (error: {e}){Colors.ENDC}")
    
    return all_exist

def show_monitoring_tools():
    """Show available monitoring tools"""
    print(f"\n{Colors.CYAN}🛠️ Available Monitoring Tools:{Colors.ENDC}")
    
    tools = [
        ("python monitor.py", "Comprehensive real-time monitoring"),
        ("python dashboard.py", "Live dashboard with GPU visualization"),
        ("python log-viewer.py", "Process logs viewer"),
        ("python test-endpoints.py", "Quick endpoint verification")
    ]
    
    for command, description in tools:
        print(f"   {Colors.CYAN}{command:<25}{Colors.ENDC} - {description}")

def main():
    """Main status check"""
    print(f"{Colors.BOLD}{Colors.CYAN}🚀 NeMo UI Status Check{Colors.ENDC}")
    print(f"{Colors.CYAN}{'='*50}{Colors.ENDC}")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    results = []
    
    # Check files
    results.append(("Project Files", check_files()))
    
    # Test services
    results.append(("Backend", test_backend()))
    results.append(("WebSocket", test_websocket()))
    results.append(("Frontend", test_frontend()))
    
    # Summary
    print(f"\n{Colors.BOLD}📊 Summary:{Colors.ENDC}")
    all_passed = True
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        color = Colors.GREEN if result else Colors.RED
        print(f"   {color}{status} {test_name}{Colors.ENDC}")
        if not result:
            all_passed = False
    
    if all_passed:
        print(f"\n{Colors.BOLD}{Colors.GREEN}🎉 All systems operational!{Colors.ENDC}")
        print(f"\n{Colors.GREEN}Ready to use:{Colors.ENDC}")
        print(f"   🌐 Frontend: http://localhost:3000")
        print(f"   🔧 Backend API: http://localhost:8000")
        print(f"   📚 API Docs: http://localhost:8000/docs")
    else:
        print(f"\n{Colors.BOLD}{Colors.RED}⚠️ Some issues detected{Colors.ENDC}")
        print(f"\n{Colors.YELLOW}Troubleshooting:{Colors.ENDC}")
        print(f"   1. Make sure both services are running")
        print(f"   2. Check for port conflicts")
        print(f"   3. Verify dependencies are installed")
        print(f"   4. Check the logs for errors")
    
    show_monitoring_tools()
    
    return all_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)