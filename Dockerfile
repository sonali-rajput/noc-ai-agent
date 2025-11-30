# Multi-stage Docker build for NOC Agent system
FROM python:3.12-slim AS base

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    git \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN groupadd -r nocagent && useradd -r -g nocagent nocagent

# Set working directory
WORKDIR /app

# Copy requirements and pyproject.toml first for better caching
COPY requirements.txt .
COPY pyproject.toml .

# Install only requirements first (for better caching)
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY src/ ./src/

# Install the package in editable mode
RUN pip install --no-cache-dir -e .

# Create necessary directories
RUN mkdir -p logs data temp && \
    chown -R nocagent:nocagent /app

# Switch to non-root user
USER nocagent

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Default command
CMD ["python", "-m", "uvicorn", "noc_agent.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

# Production stage
FROM base AS production

# Set production environment
ENV ENVIRONMENT=production \
    DEBUG=false \
    LOG_LEVEL=INFO

CMD ["python", "-m", "uvicorn", "noc_agent.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]

# Development stage
FROM base AS development

# Switch back to root to install dev deps
USER root

# Install development dependencies
RUN pip install --no-cache-dir -e ".[dev]"

# Switch back to non-root
USER nocagent

# Set development environment
ENV ENVIRONMENT=development \
    DEBUG=true \
    LOG_LEVEL=DEBUG

# Expose additional ports for development
EXPOSE 8080 5678

# Development command with hot reload
CMD ["python", "-m", "uvicorn", "noc_agent.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]