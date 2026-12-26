# OpenBench AI — Hugging Face Spaces & Production Docker Image
# Serves FastAPI backend on port 7860 (0.0.0.0:7860).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=production \
    PORT=7860

WORKDIR /app

COPY apps/api/requirements.txt ./apps/api/requirements.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r apps/api/requirements.txt

COPY packages ./packages
COPY benchmarks ./benchmarks
COPY apps/api ./apps/api

RUN useradd -m -u 1000 openbench && chown -R openbench:openbench /app
USER openbench

EXPOSE 7860

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:7860/api/v1/health')"

CMD ["uvicorn", "apps.api.app.main:app", "--host", "0.0.0.0", "--port", "7860"]
