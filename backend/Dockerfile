# syntax=docker/dockerfile:1.7

FROM python:3.12-slim-bookworm AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /build

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY ml /build/ml
COPY backend /build/backend

RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --upgrade pip \
    && /opt/venv/bin/pip install /build/ml /build/backend


FROM python:3.12-slim-bookworm AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH="/app" \
    APP_ENV=production

WORKDIR /app

RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin nephroai \
    && mkdir -p /app/backend/data \
    && chown -R nephroai:nephroai /app

COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /build/ml /app/ml
COPY --from=builder /build/backend /app/backend
COPY backend/docker-entrypoint.sh /app/backend/docker-entrypoint.sh

RUN chmod 755 /app/backend/docker-entrypoint.sh \
    && chown -R nephroai:nephroai /app /opt/venv

USER nephroai
WORKDIR /app/backend

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=40s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"

ENTRYPOINT ["/app/backend/docker-entrypoint.sh"]
