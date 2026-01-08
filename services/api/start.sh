#!/bin/bash
set -e

echo "Waiting for database..."
until pg_isready -h postgres -U vulnscope; do
  echo "Waiting for postgres..."
  sleep 2
done

echo "Database is ready!"

echo "Running migrations..."
cd /app
alembic upgrade head || echo "Migrations may have already been applied"

echo "Seeding database..."
python seed.py || echo "Seed may have already been run"

echo "Starting API server..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000

