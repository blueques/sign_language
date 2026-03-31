#!/bin/bash
# ── Quick Start Script ──────────────────────────────────────
# Usage:
#   ./run.sh              — Start server (dev mode with reload)
#   ./run.sh prod         — Start server (production mode)
#   ./run.sh test         — Run tests
#   ./run.sh docker       — Build and run with Docker
#   ./run.sh clean        — Clean up temp files

set -e

case "${1:-dev}" in

  dev)
    echo "Starting development server..."
    echo "  Docs:   http://localhost:8000/docs"
    echo "  Redoc:  http://localhost:8000/redoc"
    echo "  Health: http://localhost:8000/health"
    echo ""
    uvicorn app.main:app \
      --host 0.0.0.0 \
      --port 8000 \
      --reload \
      --log-level info
    ;;

  prod)
    echo "Starting production server..."
    uvicorn app.main:app \
      --host 0.0.0.0 \
      --port 8000 \
      --workers 4 \
      --log-level warning \
      --access-log
    ;;

  test)
    echo "Running tests..."
    python -m pytest tests/ -v --tb=short -x
    ;;

  docker)
    echo "Building and starting Docker container..."
    docker-compose up --build -d
    echo ""
    echo "Container running. Logs:"
    docker-compose logs -f
    ;;

  clean)
    echo "Cleaning up..."
    find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
    find . -type f -name "*.pyc" -delete 2>/dev/null || true
    rm -rf .pytest_cache .mypy_cache
    rm -f uploads/audio/* uploads/video/* 2>/dev/null || true
    echo "Done."
    ;;

  *)
    echo "Usage: $0 {dev|prod|test|docker|clean}"
    exit 1
    ;;
esac
