# Multi-stage production Dockerfile for Royal Seventeen
# Stage 1: Build React + TypeScript + Tailwind frontend
FROM node:22-alpine AS frontend-build
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: Python FastAPI backend + built frontend
FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=production \
    STORAGE_DIR=/data \
    FRONTEND_DIST=/app/frontend/dist

WORKDIR /app/backend

# Install curl for healthcheck and LibreOffice Calc (headless) for optional formula cache recalculation on downloads
RUN apt-get update && apt-get install -y --no-install-recommends \
      curl \
      libreoffice-calc \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/app ./app
COPY --from=frontend-build /app/frontend/dist /app/frontend/dist

# Non-root user with persistent /data volume
RUN useradd --create-home --shell /bin/bash appuser \
    && mkdir -p /data/backups /data/secrets /data/uploads \
    && chown -R appuser:appuser /app /data

USER appuser
VOLUME ["/data"]
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD curl -fsS http://127.0.0.1:8000/api/health || exit 1

# Single worker ensures coordinated, serialised access to Birthday_Management.xlsx
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--proxy-headers"]
