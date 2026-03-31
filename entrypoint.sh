#!/bin/sh

# Exit on any error
set -e

echo "Running migrations..."
/app/.venv/bin/alembic upgrade head

echo "Starting FastAPI application..."
/app/.venv/bin/fastapi run app/main.py --host 0.0.0.0 --port 8000

