# ---------- 1. build the PWA ----------
FROM node:22-alpine AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---------- 2. API + static PWA on one Cloud Run service ----------
FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8080 ENV=production STORE_BACKEND=firestore SEED_ON_STARTUP=false
WORKDIR /app
# poppler's pdftotext: OEM manual text extraction, ~15x faster than pypdf and more complete (pypdf stays as fallback)
RUN apt-get update && apt-get install -y --no-install-recommends poppler-utils && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY --from=web /web/dist ./frontend/dist
ENV FRONTEND_DIST=/app/frontend/dist
RUN useradd --uid 10001 --no-create-home appuser
USER appuser
EXPOSE 8080
# single worker: the in-process event hub fans out approval events to voice sessions (see docs/DEPLOYMENT.md)
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
