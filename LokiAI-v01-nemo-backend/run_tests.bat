@echo off
REM Script to run tests inside Docker container with NeMo environment (Windows)

echo Checking NGC login status...
docker pull nvcr.io/nvidia/nemo:24.09 >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo NGC login required. Please run: ngc_login.bat
    echo.
    exit /b 1
)

echo Building NeMo backend Docker image...
docker build -t nemo-backend .

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo Build failed. Please check the error messages above.
    exit /b 1
)

echo.
echo Verifying NeMo environment...
docker run --rm --gpus all -v "%cd%:/app" -w /app nemo-backend python verify_nemo.py

echo.
echo Running tests inside Docker container with GPU support...
docker run --rm --gpus all -v "%cd%:/app" -w /app nemo-backend pytest tests/ -v --tb=short

echo.
echo All tests completed!
