# syntax=docker/dockerfile:1.7

FROM python:3.12-slim-bookworm AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /build
COPY dash_app /build/dash_app

RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --upgrade pip \
    && /opt/venv/bin/pip install /build/dash_app gunicorn


FROM python:3.12-slim-bookworm AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    NEPHROAI_API_BASE_URL=http://backend:8000 \
    DASH_HOST=0.0.0.0 \
    DASH_PORT=8050

WORKDIR /app

RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin nephroai

COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /build/dash_app /app/dash_app

RUN chown -R nephroai:nephroai /app /opt/venv

USER nephroai
WORKDIR /app/dash_app

EXPOSE 8050

HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8050/', timeout=3)"

CMD ["gunicorn", "--bind", "0.0.0.0:8050", "--workers", "1", "--threads", "4", "app:server"]
