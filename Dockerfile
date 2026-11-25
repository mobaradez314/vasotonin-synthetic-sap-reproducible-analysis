# VASOTONIN Analysis Dockerfile
# Reproducible environment for VASOTONIN synthetic hypertension study analysis

FROM python:3.12-slim

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the entire repository
COPY . .

# Set PYTHONPATH
ENV PYTHONPATH=/app/src

# Default command runs verification
CMD ["python", "scripts/verify_outputs.py"]