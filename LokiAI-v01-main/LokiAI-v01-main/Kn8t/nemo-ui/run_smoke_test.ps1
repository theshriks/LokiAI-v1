#!/usr/bin/env pwsh
# Helper script to run the NeMo UI smoke test suite (PowerShell)

$ErrorActionPreference = "Stop"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "NeMo UI Smoke Test Runner" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Check if Docker is running
try {
    docker info | Out-Null
    Write-Host "✓ Docker is running" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Docker is not running. Please start Docker Desktop." -ForegroundColor Red
    exit 1
}

# Check if services are running
$servicesRunning = docker-compose ps --services --filter "status=running" 2>$null
if ($servicesRunning -match "backend|frontend|nginx") {
    Write-Host "✓ Services are already running" -ForegroundColor Green
} else {
    Write-Host "Services are not running. Starting services..." -ForegroundColor Yellow
    docker-compose up --build -d
    
    Write-Host "Waiting for services to be healthy (60 seconds)..." -ForegroundColor Yellow
    Start-Sleep -Seconds 60
}

# Check service health
Write-Host ""
Write-Host "Checking service health..." -ForegroundColor Cyan
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/health" -TimeoutSec 5 -UseBasicParsing
    if ($response.StatusCode -eq 200) {
        Write-Host "✓ Services are healthy" -ForegroundColor Green
    }
} catch {
    Write-Host "⚠ Warning: Health check failed, but continuing with smoke test..." -ForegroundColor Yellow
}

# Run the smoke test
Write-Host ""
Write-Host "Running smoke test suite..." -ForegroundColor Cyan
Write-Host ""

python smoke_test.py
$exitCode = $LASTEXITCODE

# Print results
Write-Host ""
if ($exitCode -eq 0) {
    Write-Host "==========================================" -ForegroundColor Green
    Write-Host "✓ All smoke tests passed!" -ForegroundColor Green
    Write-Host "==========================================" -ForegroundColor Green
} else {
    Write-Host "==========================================" -ForegroundColor Red
    Write-Host "✗ Some smoke tests failed" -ForegroundColor Red
    Write-Host "==========================================" -ForegroundColor Red
    Write-Host ""
    Write-Host "To view service logs:" -ForegroundColor Yellow
    Write-Host "  docker-compose logs backend" -ForegroundColor Yellow
    Write-Host "  docker-compose logs frontend" -ForegroundColor Yellow
    Write-Host "  docker-compose logs nginx" -ForegroundColor Yellow
}

exit $exitCode
