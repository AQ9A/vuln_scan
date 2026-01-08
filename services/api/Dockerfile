FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    curl \
    bash \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY services/api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY services/api /app

# Expose port
EXPOSE 8000

# Copy startup script
COPY services/api/start.sh /start.sh
RUN chmod +x /start.sh

# Run application
CMD ["/start.sh"]
