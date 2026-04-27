#!/bin/bash

# Development helper script

case "$1" in
  start)
    echo "Starting NeMo backend in development mode..."
    docker-compose up --build
    ;;
  
  stop)
    echo "Stopping NeMo backend..."
    docker-compose down
    ;;
  
  restart)
    echo "Restarting NeMo backend..."
    docker-compose restart
    ;;
  
  logs)
    echo "Showing logs..."
    docker-compose logs -f backend
    ;;
  
  shell)
    echo "Opening shell in backend container..."
    docker-compose exec backend bash
    ;;
  
  test)
    echo "Running tests..."
    ./run_tests.sh
    ;;
  
  verify)
    echo "Verifying NeMo environment..."
    docker-compose exec backend python verify_nemo.py
    ;;
  
  build)
    echo "Building Docker image..."
    docker-compose build
    ;;
  
  clean)
    echo "Cleaning up Docker resources..."
    docker-compose down -v
    docker rmi nemo-backend 2>/dev/null || true
    echo "Cleanup complete!"
    ;;
  
  *)
    echo "NeMo Backend Development Helper"
    echo ""
    echo "Usage: ./dev.sh [command]"
    echo ""
    echo "Commands:"
    echo "  start    - Start the backend service"
    echo "  stop     - Stop the backend service"
    echo "  restart  - Restart the backend service"
    echo "  logs     - Show backend logs"
    echo "  shell    - Open bash shell in container"
    echo "  test     - Run test suite"
    echo "  verify   - Verify NeMo environment"
    echo "  build    - Build Docker image"
    echo "  clean    - Clean up Docker resources"
    echo ""
    exit 1
    ;;
esac
