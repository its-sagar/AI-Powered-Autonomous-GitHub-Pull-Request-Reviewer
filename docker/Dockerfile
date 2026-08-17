# ============================================================
# Multi-stage Production Dockerfile
# ============================================================
FROM python:3.12-slim AS base

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    curl \
    build-essential \
    libpq-dev \
    docker.io \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# ── Dependencies stage ──────────────────────────────────────
FROM base AS dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# ── Production stage ────────────────────────────────────────
FROM dependencies AS production
COPY . .

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser
RUN mkdir -p /tmp/repos && chown -R appuser:appuser /tmp/repos

USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
