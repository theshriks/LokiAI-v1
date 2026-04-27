#!/usr/bin/env python3
"""
Verification script to check NeMo installation and executables.
Run this inside the Docker container to verify the environment.
"""
import sys
import subprocess
import shutil
from pathlib import Path


def check_command(command: str, description: str) -> bool:
    """Check if a command is available."""
    print(f"Checking {description}...", end=" ")
    if shutil.which(command):
        print("✓ Found")
        return True
    else:
        print("✗ Not found")
        return False


def check_python_package(package: str) -> bool:
    """Check if a Python package is importable."""
    print(f"Checking Python package '{package}'...", end=" ")
    try:
        __import__(package)
        print("✓ Installed")
        return True
    except ImportError:
        print("✗ Not installed")
        return False


def get_nemo_version():
    """Get NeMo version."""
    try:
        import nemo
        print(f"NeMo version: {nemo.__version__}")
        return True
    except Exception as e:
        print(f"Failed to get NeMo version: {e}")
        return False


def check_gpu():
    """Check GPU availability."""
    print("\nChecking GPU availability...")
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            print("✓ GPU(s) detected:")
            for line in result.stdout.strip().split("\n"):
                print(f"  - {line}")
            return True
        else:
            print("✗ nvidia-smi failed")
            return False
    except Exception as e:
        print(f"✗ GPU check failed: {e}")
        return False


def main():
    """Run all verification checks."""
    print("=" * 60)
    print("NeMo Backend Environment Verification")
    print("=" * 60)
    print()
    
    all_checks = []
    
    # Check Python packages
    print("Python Packages:")
    all_checks.append(check_python_package("nemo"))
    all_checks.append(check_python_package("torch"))
    all_checks.append(check_python_package("fastapi"))
    all_checks.append(check_python_package("pytest"))
    all_checks.append(check_python_package("hypothesis"))
    print()
    
    # Check NeMo version
    print("NeMo Installation:")
    all_checks.append(get_nemo_version())
    print()
    
    # Check system commands
    print("System Commands:")
    all_checks.append(check_command("python", "Python"))
    all_checks.append(check_command("nvidia-smi", "NVIDIA SMI"))
    print()
    
    # Check GPU
    all_checks.append(check_gpu())
    print()
    
    # Check directories
    print("Directories:")
    for dir_path in ["/checkpoints", "/logs", "/app"]:
        exists = Path(dir_path).exists()
        status = "✓" if exists else "✗"
        print(f"{status} {dir_path}")
        all_checks.append(exists)
    print()
    
    # Summary
    print("=" * 60)
    passed = sum(all_checks)
    total = len(all_checks)
    print(f"Verification: {passed}/{total} checks passed")
    
    if passed == total:
        print("✓ Environment is ready!")
        return 0
    else:
        print("✗ Some checks failed. Please review the output above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
