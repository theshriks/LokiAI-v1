#!/bin/bash
# Helper script to run the NeMo UI smoke test suite

set -e

echo "=========================================="
echo "NeMo UI Smoke Test Runner"
echo "=========================================="
echo ""

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "ERROR: Docker is not running. Please start Docker Desktop."
    exit 1
fi

# Check if services are running
if ! docker-compose ps | grep -q "Up"; then
    echo "Services are not running. Starting services..."
    docker-compose up --build -d
    
    echo "Waiting for services to be healthy (60 seconds)..."
    sleep 60
else
    echo "Services are already running."
fi

# Check service health
echo ""
echo "Checking service health..."
if curl -s http://localhost:8000/health > /dev/null; then
    echo "✓ Services are healthy"
else
    echo "⚠ Warning: Health check failed, but continuing with smoke test..."
fi

# Run the smoke test
echo ""
echo "Running smoke test suite..."
echo ""
python3 smoke_test.py

# Capture exit code
EXIT_CODE=$?

echo ""
if [ $EXIT_CODE -eq 0 ]; then
    echo "=========================================="
    echo "✓ All smoke tests passed!"
    echo "=========================================="
else
    echo "=========================================="
    echo "✗ Some smoke tests failed"
    echo "=========================================="
    echo ""
    echo "To view service logs:"
    echo "  docker-compose logs backend"
    echo "  docker-compose logs frontend"
    echo "  docker-compose logs nginx"
fi

exit $EXIT_CODE
