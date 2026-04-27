@echo off
REM Setup script for NeMo Backend (Windows)

echo Setting up NeMo Backend...
echo.

REM Create .env file if it doesn't exist
if not exist .env (
    echo Creating .env file from template...
    copy .env.example .env
    echo Created .env file (edit it to add your API keys)
) else (
    echo .env file already exists
)

REM Create directories
echo Creating directories...
if not exist checkpoints mkdir checkpoints
if not exist logs mkdir logs

echo.
echo Setup complete!
echo.
echo Next steps:
echo 1. Edit .env file to add your API keys (optional)
echo 2. Run 'run_tests.bat' to verify everything works
echo 3. Run 'docker-compose up --build' to start the backend
echo.
echo For detailed instructions, see DOCKER_SETUP.md
