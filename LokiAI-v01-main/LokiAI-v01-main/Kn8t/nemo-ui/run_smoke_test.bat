@echo off
REM Helper script to run the NeMo UI smoke test suite (Windows)

echo ==========================================
echo NeMo UI Smoke Test Runner
echo ==========================================
echo.

REM Check if Docker is running
docker info >nul 2>&1
if errorlevel 1 (
    echo ERROR: Docker is not running. Please start Docker Desktop.
    exit /b 1
)

REM Check if services are running
docker-compose ps | findstr "Up" >nul 2>&1
if errorlevel 1 (
    echo Services are not running. Starting services...
    docker-compose up --build -d
    
    echo Waiting for services to be healthy (60 seconds)...
    timeout /t 60 /nobreak >nul
) else (
    echo Services are already running.
)

REM Check service health
echo.
echo Checking service health...
curl -s http://localhost:8000/health >nul 2>&1
if errorlevel 1 (
    echo Warning: Health check failed, but continuing with smoke test...
) else (
    echo Services are healthy
)

REM Run the smoke test
echo.
echo Running smoke test suite...
echo.
python smoke_test.py

REM Capture exit code
set EXIT_CODE=%ERRORLEVEL%

echo.
if %EXIT_CODE% equ 0 (
    echo ==========================================
    echo All smoke tests passed!
    echo ==========================================
) else (
    echo ==========================================
    echo Some smoke tests failed
    echo ==========================================
    echo.
    echo To view service logs:
    echo   docker-compose logs backend
    echo   docker-compose logs frontend
    echo   docker-compose logs nginx
)

exit /b %EXIT_CODE%
