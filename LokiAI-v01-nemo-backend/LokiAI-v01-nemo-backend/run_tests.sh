#!/bin/bash

# Script to run tests inside Docker container with NeMo environment

set -e

echo "Checking NGC login status..."
if ! docker pull nvcr.io/nvidia/nemo:24.09 >/dev/null 2>&1; then
    echo ""
    echo "NGC login required. Please run: ./ngc_login.sh"
    echo ""
    exit 1
fi

echo "Building NeMo backend Docker image..."
docker build -t nemo-backend .

echo ""
echo "Verifying NeMo environment..."
docker run --rm \
  --gpus all \
  -v "$(pwd):/app" \
  -w /app \
  nemo-backend \
  python verify_nemo.py

echo ""
echo "Running tests inside Docker container with GPU support..."
docker run --rm \
  --gpus all \
  -v "$(pwd):/app" \
  -w /app \
  nemo-backend \
  pytest tests/ -v --tb=short

echo ""
echo "All tests completed!"
