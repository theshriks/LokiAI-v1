@echo off
echo ============================================================================
echo   LokiAI v1 - Quick Push to GitHub
echo ============================================================================
echo.
echo Repository: https://github.com/theshriks/LokiAI-v1
echo.
echo IMPORTANT: You need to authenticate with the 'theshriks' GitHub account
echo.
echo ============================================================================
echo.

REM Push to GitHub
echo Pushing to GitHub...
echo.
git push -u origin main

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ============================================================================
    echo SUCCESS! Main branch pushed to GitHub
    echo ============================================================================
    echo.
    echo View at: https://github.com/theshriks/LokiAI-v1
    echo.
) else (
    echo.
    echo ============================================================================
    echo AUTHENTICATION NEEDED
    echo ============================================================================
    echo.
    echo If you see a 403 error, you need to authenticate with GitHub.
    echo.
    echo Option 1: Use Git Credential Manager
    echo   - Windows will prompt for credentials
    echo   - Login with 'theshriks' account
    echo.
    echo Option 2: Use Personal Access Token
    echo   1. Go to: https://github.com/settings/tokens
    echo   2. Generate new token (classic)
    echo   3. Select 'repo' scope
    echo   4. Copy the token
    echo   5. Run: git remote set-url origin https://TOKEN@github.com/theshriks/LokiAI-v1.git
    echo   6. Run this script again
    echo.
    echo Option 3: Use SSH
    echo   1. Set up SSH key: https://docs.github.com/en/authentication
    echo   2. Run: git remote set-url origin git@github.com:theshriks/LokiAI-v1.git
    echo   3. Run this script again
    echo.
)

pause
