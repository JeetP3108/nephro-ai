# NephroAI backend

FastAPI service for research-only model exploration. See the repository root README for setup.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
# Optional TensorFlow / MLflow extras for a verified checkpoint:
# pip install -e ".[dev,ml]"
alembic upgrade head
uvicorn app.main:app --reload --app-dir .
pytest
ruff check .
```

`GET /metrics` exposes Prometheus text metrics. `NEPHROAI_RATE_LIMIT_ENABLED` and optional `NEPHROAI_API_KEY` are documented in the repository `.env.example`.

`GET /health` and `GET /ready` remain the process probes. Same-origin React clients use `GET /api/v1/health` and `GET /api/v1/ready` so the UI `/health` route can serve the workbench.

Set `NEPHROAI_SERVE_FRONTEND=true` to serve `frontend/dist` from this process. HTML navigations then receive the SPA, while JSON requests keep the API contracts. `python3 scripts/serve_demo.py` enables that mode, runs Alembic, and binds `$PORT`.
