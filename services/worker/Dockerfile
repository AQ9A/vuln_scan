FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    curl \
    nmap \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY services/worker/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY services/worker /app

# Create artifacts directory
RUN mkdir -p /app/artifacts

# Run worker
CMD ["celery", "-A", "app.celery_app", "worker", "--loglevel=info", "--concurrency=4"]

