# VitalAI Backend — optional Docker image for self-hosting anywhere that
# runs containers (a VPS, Google Cloud Run, Fly.io, etc.)
#
# NOT needed for the primary deployment path (Vercel — see README.md),
# which runs main.py directly as a Python serverless function. This file
# is kept as a fallback for anyone who'd rather run a persistent
# container instead.

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8000

WORKDIR /app

# Install dependencies first so Docker can cache this layer between
# builds when only application code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Application code
COPY main.py .

# Run as a non-root user.
RUN useradd --create-home --uid 1000 appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)" || exit 1

# Bind to 0.0.0.0 so the container is reachable from outside.
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
