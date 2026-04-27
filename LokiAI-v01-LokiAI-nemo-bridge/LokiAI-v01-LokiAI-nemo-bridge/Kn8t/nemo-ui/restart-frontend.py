#!/usr/bin/env python3
"""
Quick script to restart the frontend with performance optimizations
"""
import subprocess
import sys
import os
import time
from pathlib import Path

def run_command(cmd, cwd=None):
    """Run a command and return the result"""
    try:
        result = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)

def main():
    # Ensure we're in the right directory
    if not Path("frontend").exists():
        print("❌ Error: Must run from nemo-ui directory")
        sys.exit(1)
    
    print("🔄 Restarting frontend with performance optimizations...")
    
    # Kill any existing frontend processes
    print("🛑 Stopping existing frontend processes...")
    run_command("taskkill /f /im node.exe 2>nul", cwd="frontend")
    time.sleep(2)
    
    # Start the frontend
    print("🚀 Starting optimized frontend...")
    try:
        # Start frontend in background
        subprocess.Popen(
            "npm run dev",
            shell=True,
            cwd="frontend",
            creationflags=subprocess.CREATE_NEW_CONSOLE if os.name == 'nt' else 0
        )
        
        print("✅ Frontend restarted successfully!")
        print("📊 Performance optimizations applied:")
        print("   • React.memo on components")
        print("   • useMemo for expensive calculations")
        print("   • useCallback for event handlers")
        print("   • Throttled GPU updates (500ms)")
        print("   • Debounced WebSocket messages (50ms)")
        print("   • Reduced animation durations")
        print("   • Error boundaries to prevent crashes")
        print("   • Increased polling interval (2000ms)")
        print("")
        print("🌐 Frontend should be available at: http://localhost:5173")
        print("📈 Monitor performance in browser DevTools")
        
    except Exception as e:
        print(f"❌ Error starting frontend: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()