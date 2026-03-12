# Use Python 3.11 slim image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY backend/ ./backend/
COPY frontend/ ./frontend/
COPY data/ ./data/
COPY templates/ ./templates/
COPY experiments/ ./experiments/
COPY docs/ ./docs/
COPY results/ ./results/
COPY main.py .
COPY run_context_test.py .
COPY run_amnesia_test.py .

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Expose port for FastAPI
EXPOSE 8000

# Default command
CMD ["uvicorn", "backend.api:app", "--host", "0.0.0.0", "--port", "8000"]
