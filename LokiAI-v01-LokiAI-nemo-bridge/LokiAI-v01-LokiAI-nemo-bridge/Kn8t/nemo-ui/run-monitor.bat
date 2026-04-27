@echo off
echo 🚀 NeMo UI Monitoring Scripts
echo ================================
echo.
echo Choose a monitoring tool:
echo 1. Quick Status Check
echo 2. Real-time Monitor  
echo 3. Live Dashboard
echo 4. Test Endpoints
echo 5. Log Viewer
echo.
set /p choice="Enter your choice (1-5): "

if "%choice%"=="1" (
    echo.
    echo Running status check...
    python status.py
) else if "%choice%"=="2" (
    echo.
    echo Starting real-time monitor... (Press Ctrl+C to stop)
    python monitor.py
) else if "%choice%"=="3" (
    echo.
    echo Starting live dashboard... (Press Ctrl+C to stop)
    python dashboard.py
) else if "%choice%"=="4" (
    echo.
    echo Running endpoint tests...
    python test-endpoints.py
) else if "%choice%"=="5" (
    echo.
    echo Starting log viewer... (Press Ctrl+C to stop)
    python log-viewer.py
) else (
    echo Invalid choice. Please run the script again.
)

echo.
pause