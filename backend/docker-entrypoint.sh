#!/bin/sh
set -eu

# Alembic owns schema changes. DATABASE_URL selects SQLite or PostgreSQL.
alembic upgrade head

exec uvicorn app.main:app --host 0.0.0.0 --port 8000
