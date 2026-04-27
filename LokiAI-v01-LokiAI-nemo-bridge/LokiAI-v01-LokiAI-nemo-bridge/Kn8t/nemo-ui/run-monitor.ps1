# NeMo UI Monitoring Scripts PowerShell Launcher

Write-Host "🚀 NeMo UI Monitoring Scripts" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Choose a monitoring tool:" -ForegroundColor Yellow
Write-Host "1. Quick Status Check" -ForegroundColor White
Write-Host "2. Real-time Monitor" -ForegroundColor White  
Write-Host "3. Live Dashboard" -ForegroundColor White
Write-Host "4. Test Endpoints" -ForegroundColor White
Write-Host "5. Log Viewer" -ForegroundColor White
Write-Host ""

$choice = Read-Host "Enter your choice (1-5)"

switch ($choice) {
    "1" {
        Write-Host ""
        Write-Host "Running status check..." -ForegroundColor Green
        python status.py
    }
    "2" {
        Write-Host ""
        Write-Host "Starting real-time monitor... (Press Ctrl+C to stop)" -ForegroundColor Green
        python monitor.py
    }
    "3" {
        Write-Host ""
        Write-Host "Starting live dashboard... (Press Ctrl+C to stop)" -ForegroundColor Green
        python dashboard.py
    }
    "4" {
        Write-Host ""
        Write-Host "Running endpoint tests..." -ForegroundColor Green
        python test-endpoints.py
    }
    "5" {
        Write-Host ""
        Write-Host "Starting log viewer... (Press Ctrl+C to stop)" -ForegroundColor Green
        python log-viewer.py
    }
    default {
        Write-Host "Invalid choice. Please run the script again." -ForegroundColor Red
    }
}

Write-Host ""
Read-Host "Press Enter to continue"