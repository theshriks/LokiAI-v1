@echo off
REM ============================================================================
REM LokiAI v1 - Quick Push to GitHub
REM ============================================================================

echo.
echo ============================================================================
echo   LokiAI v1 - Push to GitHub
echo ============================================================================
echo.
echo WARNING: CONFIDENTIAL PROJECT - USING SEPARATE GITHUB ACCOUNT
echo.
echo Repository: https://github.com/theshriks/LokiAI-v1
echo.
echo ============================================================================
echo.

REM Check if PowerShell is available
where powershell >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: PowerShell is not available!
    echo Please run the setup-git-and-push.ps1 script manually.
    pause
    exit /b 1
)

REM Run the PowerShell script
echo Running PowerShell setup script...
echo.
powershell -ExecutionPolicy Bypass -File "%~dp0setup-git-and-push.ps1"

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ============================================================================
    echo SUCCESS! All branches pushed to GitHub
    echo ============================================================================
    echo.
) else (
    echo.
    echo ============================================================================
    echo ERROR! Something went wrong
    echo ============================================================================
    echo.
    echo Please check the error messages above or run manually.
    echo.
)

pause
