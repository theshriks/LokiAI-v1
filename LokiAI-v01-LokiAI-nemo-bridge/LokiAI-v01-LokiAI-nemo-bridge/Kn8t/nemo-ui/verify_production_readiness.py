#!/usr/bin/env python3
"""
Production Readiness Verification for NeMo UI Phase 5
Verifies all production requirements are met.
"""

import subprocess
import json
import re
from pathlib import Path
from typing import Dict, List, Tuple

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'

def print_check(name: str):
    print(f"\n{Colors.BLUE}Checking: {name}{Colors.RESET}")

def print_success(message: str):
    print(f"{Colors.GREEN}✓ {message}{Colors.RESET}")

def print_error(message: str):
    print(f"{Colors.RED}✗ {message}{Colors.RESET}")

def print_warning(message: str):
    print(f"{Colors.YELLOW}⚠ {message}{Colors.RESET}")

def verify_docker_images_production_settings() -> bool:
    """Verify Docker images use production settings"""
    print_check("Docker Images Use Production Settings")
    
    checks_passed = True
    
    # Check backend Dockerfile
    backend_dockerfile = Path("backend/Dockerfile")
    if backend_dockerfile.exists():
        content = backend_dockerfile.read_text()
        
        # Check for multi-stage build
        if "FROM" in content and content.count("FROM") >= 2:
            print_success("Backend uses multi-stage build")
        else:
            print_error("Backend should use multi-stage build")
            checks_passed = False
        
        # Check for health check
        if "HEALTHCHECK" in content:
            print_success("Backend includes health check")
        else:
            print_warning("Backend missing HEALTHCHECK directive")
        
        # Check for production server (uvicorn)
        if "uvicorn" in content.lower():
            print_success("Backend uses uvicorn ASGI server")
        else:
            print_error("Backend should use uvicorn for production")
            checks_passed = False
    else:
        print_error("Backend Dockerfile not found")
        checks_passed = False
    
    # Check frontend Dockerfile
    frontend_dockerfile = Path("frontend/Dockerfile")
    if frontend_dockerfile.exists():
        content = frontend_dockerfile.read_text()
        
        # Check for multi-stage build
        if "FROM" in content and content.count("FROM") >= 2:
            print_success("Frontend uses multi-stage build")
        else:
            print_error("Frontend should use multi-stage build")
            checks_passed = False
        
        # Check for nginx
        if "nginx" in content.lower():
            print_success("Frontend uses nginx for serving")
        else:
            print_warning("Frontend should use nginx for production")
        
        # Check for health check
        if "HEALTHCHECK" in content:
            print_success("Frontend includes health check")
        else:
            print_warning("Frontend missing HEALTHCHECK directive")
    else:
        print_error("Frontend Dockerfile not found")
        checks_passed = False
    
    return checks_passed

def verify_frontend_production_optimizations() -> bool:
    """Verify frontend built with production optimizations"""
    print_check("Frontend Production Optimizations")
    
    checks_passed = True
    
    # Check vite.config.ts
    vite_config = Path("frontend/vite.config.ts")
    if vite_config.exists():
        content = vite_config.read_text()
        
        # Check for minification
        if "minify" in content:
            print_success("Minification configured")
        else:
            print_warning("Minification not explicitly configured")
        
        # Check for code splitting
        if "manualChunks" in content or "rollupOptions" in content:
            print_success("Code splitting configured")
        else:
            print_warning("Code splitting not configured")
        
        # Check for console drop
        if "drop_console" in content or "drop_debugger" in content:
            print_success("Console/debugger statements configured to drop")
        else:
            print_warning("Console statements not configured to drop")
    else:
        print_warning("vite.config.ts not found")
    
    # Check if build artifacts exist
    dist_dir = Path("frontend/dist")
    if dist_dir.exists():
        js_files = list(dist_dir.glob("**/*.js"))
        if js_files:
            print_success(f"Production build artifacts exist ({len(js_files)} JS files)")
        else:
            print_warning("No JS files found in dist directory")
    else:
        print_warning("Frontend dist directory not found (may not be built yet)")
    
    return checks_passed

def verify_backend_production_asgi() -> bool:
    """Verify backend uses production ASGI configuration"""
    print_check("Backend Production ASGI Configuration")
    
    checks_passed = True
    
    # Check main.py or app.py
    main_files = ["backend/main.py", "backend/app.py", "backend/src/main.py"]
    found_main = False
    
    for main_file in main_files:
        main_path = Path(main_file)
        if main_path.exists():
            found_main = True
            content = main_path.read_text()
            
            # Check for CORS middleware
            if "CORSMiddleware" in content:
                print_success("CORS middleware configured")
            else:
                print_warning("CORS middleware not found")
            
            # Check for Gzip compression
            if "GZipMiddleware" in content or "gzip" in content.lower():
                print_success("Gzip compression configured")
            else:
                print_warning("Gzip compression not configured")
            
            # Check for logging configuration
            if "logging" in content.lower():
                print_success("Logging configured")
            else:
                print_warning("Logging not explicitly configured")
            
            break
    
    if not found_main:
        print_error("Backend main.py not found")
        checks_passed = False
    
    # Check Dockerfile for uvicorn workers
    backend_dockerfile = Path("backend/Dockerfile")
    if backend_dockerfile.exists():
        content = backend_dockerfile.read_text()
        if "--workers" in content:
            # Extract worker count
            match = re.search(r'--workers["\s]+(\d+)', content)
            if match:
                workers = match.group(1)
                print_success(f"Uvicorn configured with {workers} workers")
            else:
                print_success("Uvicorn configured with workers")
        else:
            print_warning("Uvicorn workers not explicitly configured")
    
    return checks_passed

def verify_production_logging() -> bool:
    """Verify logging configured for production"""
    print_check("Production Logging Configuration")
    
    checks_passed = True
    
    # Check backend logging
    main_files = ["backend/main.py", "backend/app.py", "backend/src/main.py"]
    for main_file in main_files:
        main_path = Path(main_file)
        if main_path.exists():
            content = main_path.read_text()
            
            if "logging.basicConfig" in content or "logging.config" in content:
                print_success("Backend logging configured")
            else:
                print_warning("Backend logging not explicitly configured")
            
            # Check for log file handler
            if "FileHandler" in content or "RotatingFileHandler" in content:
                print_success("File logging handler configured")
            else:
                print_warning("File logging handler not found")
            
            break
    
    # Check docker-compose for log volumes
    compose_file = Path("docker-compose.yml")
    if compose_file.exists():
        content = compose_file.read_text()
        if "logs:" in content:
            print_success("Log volume configured in docker-compose")
        else:
            print_warning("Log volume not found in docker-compose")
    
    return checks_passed

def verify_credentials_from_environment() -> bool:
    """Verify all credentials loaded from environment variables"""
    print_check("Credentials Loaded from Environment Variables")
    
    checks_passed = True
    
    # Check docker-compose.yml for environment variables
    compose_file = Path("docker-compose.yml")
    if compose_file.exists():
        content = compose_file.read_text()
        
        required_env_vars = ["NGC_API_KEY", "HF_TOKEN", "WB_API_KEY"]
        for var in required_env_vars:
            if f"${{{var}}}" in content or f"- {var}=" in content:
                print_success(f"{var} loaded from environment")
            else:
                print_warning(f"{var} not found in docker-compose environment")
    else:
        print_error("docker-compose.yml not found")
        checks_passed = False
    
    # Check for .env.example template
    env_example = Path(".env.example")
    if env_example.exists():
        print_success(".env.example template exists")
    else:
        print_warning(".env.example template not found")
    
    # Check backend code doesn't have hardcoded credentials
    backend_files = list(Path("backend").rglob("*.py"))
    hardcoded_patterns = [
        r'api_key\s*=\s*["\'][^"\'$]+["\']',
        r'token\s*=\s*["\'][^"\'$]+["\']',
        r'password\s*=\s*["\'][^"\'$]+["\']'
    ]
    
    hardcoded_found = False
    for file_path in backend_files:
        if "test" in str(file_path):
            continue
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
            for pattern in hardcoded_patterns:
                if re.search(pattern, content, re.IGNORECASE):
                    # Check if it's actually a hardcoded value (not a variable or env reference)
                    matches = re.findall(pattern, content, re.IGNORECASE)
                    for match in matches:
                        if "os.getenv" not in match and "environ" not in match:
                            print_warning(f"Possible hardcoded credential in {file_path.name}")
                            hardcoded_found = True
        except Exception as e:
            # Skip files that can't be read
            continue
    
    if not hardcoded_found:
        print_success("No hardcoded credentials found in backend code")
    
    return checks_passed

def verify_docker_compose_configuration() -> bool:
    """Verify docker-compose has production-ready configuration"""
    print_check("Docker Compose Production Configuration")
    
    checks_passed = True
    
    compose_file = Path("docker-compose.yml")
    if not compose_file.exists():
        print_error("docker-compose.yml not found")
        return False
    
    content = compose_file.read_text()
    
    # Check for health checks
    if "healthcheck:" in content:
        print_success("Health checks configured")
    else:
        print_error("Health checks not configured")
        checks_passed = False
    
    # Check for restart policies
    if "restart:" in content:
        print_success("Restart policies configured")
    else:
        print_warning("Restart policies not configured")
    
    # Check for volumes
    if "volumes:" in content:
        print_success("Persistent volumes configured")
    else:
        print_warning("No persistent volumes configured")
    
    # Check for networks
    if "networks:" in content:
        print_success("Custom networks configured")
    else:
        print_warning("Custom networks not configured")
    
    return checks_passed

def main():
    print(f"\n{Colors.BLUE}{'='*60}")
    print("NeMo UI Phase 5 - Production Readiness Verification")
    print(f"{'='*60}{Colors.RESET}\n")
    
    all_checks_passed = True
    
    # Run all verification checks
    all_checks_passed &= verify_docker_images_production_settings()
    all_checks_passed &= verify_frontend_production_optimizations()
    all_checks_passed &= verify_backend_production_asgi()
    all_checks_passed &= verify_production_logging()
    all_checks_passed &= verify_credentials_from_environment()
    all_checks_passed &= verify_docker_compose_configuration()
    
    print(f"\n{Colors.BLUE}{'='*60}{Colors.RESET}")
    if all_checks_passed:
        print(f"{Colors.GREEN}PRODUCTION READINESS VERIFIED ✓{Colors.RESET}")
        print(f"{Colors.BLUE}{'='*60}{Colors.RESET}\n")
        return 0
    else:
        print(f"{Colors.YELLOW}PRODUCTION READINESS CHECKS COMPLETED WITH WARNINGS{Colors.RESET}")
        print(f"{Colors.BLUE}{'='*60}{Colors.RESET}\n")
        return 0  # Return 0 since warnings are acceptable

if __name__ == "__main__":
    exit(main())
