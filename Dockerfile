# ==========================================
# FoldX Mutation Explorer API - Dockerfile
# ==========================================
# Multi-stage build for production deployment
# Includes Python dependencies and FoldX executable

FROM python:3.9-slim as base

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    wget \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN useradd -m -u 1000 foldx && chown -R foldx:foldx /app

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ==========================================
# Stage 2: Add FoldX executable
# ==========================================
FROM base as foldx-setup

# FoldX installation
# NOTE: Replace this section with actual FoldX download/installation
# FoldX requires registration and license acceptance
# For this example, we assume FoldX is placed in ./foldx_binary/

# Create directories for FoldX
RUN mkdir -p /opt/foldx /opt/foldx/rotabase

# Copy FoldX executable (you must provide this after obtaining license)
# COPY ./foldx_binary/foldx /opt/foldx/foldx
# RUN chmod +x /opt/foldx/foldx

# Copy FoldX rotabase files (required for FoldX operation)
# COPY ./foldx_binary/rotabase.txt /opt/foldx/rotabase/

# Add FoldX to PATH
ENV PATH="/opt/foldx:${PATH}"
ENV FOLDX_BINARY="/opt/foldx/foldx"
ENV FOLDX_ROTABASE="/opt/foldx/rotabase"

# ==========================================
# Stage 3: Application Setup
# ==========================================
FROM foldx-setup as application

# Copy application code
COPY app.py .
COPY foldx_runner.py .
COPY config.py .

# Create directories for logs and temp files
RUN mkdir -p /app/logs /app/temp && \
    chown -R foldx:foldx /app/logs /app/temp

# Switch to non-root user
USER foldx

# Expose port
EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:5000/health')"

# Run with gunicorn for production
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "--timeout", "300", "--access-logfile", "-", "--error-logfile", "-", "app:app"]

# ==========================================
# Build Instructions:
# ==========================================
# 1. Obtain FoldX from: https://foldxsuite.crg.eu/
# 2. Place foldx executable in ./foldx_binary/foldx
# 3. Place rotabase.txt in ./foldx_binary/
# 4. Build: docker build -t foldx-api:latest .
# 5. Run: docker run -p 5000:5000 foldx-api:latest
# ==========================================
