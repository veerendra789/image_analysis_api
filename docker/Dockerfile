# Multi-stage Dockerfile for Image Analysis API

# === Stage 1: Builder - install dependencies ===
FROM python:3.9-slim AS builder

WORKDIR /app

# Use a runtime-focused requirements file for the image. This keeps the
# container smaller by excluding dev-only packages (pytest, fakeredis,
# etc.) and heavy training dependencies that are not required at
# runtime.
COPY requirements.runtime.txt ./requirements.runtime.txt

# Increase pip's network timeout to make installs more robust on
# slower or flaky connections inside the build environment.
RUN python -m pip install --no-cache-dir --default-timeout=120 -r requirements.runtime.txt


# === Stage 2: Runtime image ===
FROM python:3.9-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Install curl for container health checks
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# Copy installed Python packages from builder
COPY --from=builder /usr/local/lib/python3.9/site-packages /usr/local/lib/python3.9/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application source
COPY app/ ./app/
COPY tests/ ./tests/
COPY scripts/ ./scripts/
COPY requirements.txt ./requirements.txt
COPY pyproject.toml ./pyproject.toml

RUN chmod +x scripts/*.sh || true

EXPOSE 8000

# Default command for the API service
CMD ["bash", "scripts/start_api.sh"]
