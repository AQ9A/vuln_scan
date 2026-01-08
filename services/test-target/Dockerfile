FROM python:3.11-slim

WORKDIR /app

# Install dependencies
RUN pip install --no-cache-dir flask flask-cors

# Copy test target app
COPY services/test-target/app.py .

EXPOSE 8080

CMD ["python", "app.py"]

