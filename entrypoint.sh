#!/bin/sh

# Exit on any error
set -e

echo "Running migrations..."
/app/.venv/bin/alembic upgrade head

echo "Starting FastAPI application..."
/app/.venv/bin/gunicorn \
    -w 1 \
    -k uvicorn.workers.UvicornWorker \
    app.main:app \
    --bind 0.0.0.0:8000