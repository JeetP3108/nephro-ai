# NephroAI deployment

Research-only workbench. These instructions package the FastAPI API and its clients. They do not claim clinical validation, HIPAA compliance, FDA approval, or GxP certification.

FastAPI remains the single source of truth. React, Streamlit, and Plotly Dash call the API. They do not load weights or write the database.

## One-command Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

Default services:

| Service | URL | Role |
| --- | --- | --- |
| React workbench | http://localhost:3000 | Nginx static UI, `/api` reverse proxy, SPA fallback |
| FastAPI | http://localhost:8000 | Inference, validation, persistence, `/health`, `/ready`, `/metrics` |
| Streamlit | http://localhost:8501 | Researcher playground |
| Plotly Dash | http://localhost:8050 | Evaluation analytics |
| PostgreSQL | localhost:5432 | Production-style persistence |

The backend waits for a healthy Postgres container, then runs `alembic upgrade head` and `uvicorn`. Leave `NEPHROAI_MODEL_PATH` empty to serve the labeled `DemoModelAdapter` (`mode: "demo"`, `research_only: true`).

Direct navigation to `http://localhost:3000/health` serves the React System Health page. Backend probes stay on the API origin: `GET http://localhost:8000/health` and `GET http://localhost:8000/ready`. The React client reads the same probes through `/api/v1/health` and `/api/v1/ready`.

Stop the stack with `docker compose down`. Add `-v` only when you intend to delete named volumes.

## Optional profiles

### Observability

```bash
docker compose --profile observability up --build
```

- Prometheus: http://localhost:9090
- Grafana: http://localhost:3001

Compose mounts `observability/prometheus/prometheus.compose.yml`, which scrapes `backend:8000/metrics`. Host-local Prometheus continues to use `observability/prometheus/prometheus.yml` with `localhost:8000`.

Grafana loads the Compose datasource (`http://prometheus:9090`) and the pre-provisioned NephroAI dashboard. The local-dev Grafana login is `GRAFANA_ADMIN_USER` / `GRAFANA_ADMIN_PASSWORD` from `.env`. Change those values before exposing the host.

### MLflow

```bash
docker compose --profile mlflow up --build
```

MLflow listens on http://localhost:5000 and stores runs in the `mlflow-data` volume. To make the API report tracking status, set:

```bash
MLFLOW_TRACKING_URI=http://mlflow:5000
```

in `.env` and recreate the backend container. Registry presence is not clinical validation. MLflow credentials stay in the environment.

Both profiles can run together:

```bash
docker compose --profile observability --profile mlflow up --build
```

## Environment variables

Copy `.env.example` to `.env`. Compose interpolates that file and applies the service `environment` block on top.

| Variable | Local-dev default | Notes |
| --- | --- | --- |
| `DATABASE_URL` | Compose sets PostgreSQL | Host processes may keep SQLite |
| `POSTGRES_PASSWORD` | `local-dev-only` | Change before any shared host |
| `CORS_ORIGINS` | localhost React, Streamlit, Dash | No wildcard in production |
| `NEPHROAI_API_KEY` | empty | Optional write-endpoint guard |
| `NEPHROAI_MODEL_PATH` | empty | Empty keeps Demo Mode |
| `MLFLOW_TRACKING_URI` | empty | Optional |
| `GRAFANA_ADMIN_PASSWORD` | `local-dev-only` | Observability profile only |
| `VITE_API_BASE_URL` | empty | Empty keeps same-origin `/api` calls |

Do not commit `.env`. Do not put MLflow passwords or API keys in source, images, or logs.

Images run as non-root users, expose healthchecks, and keep uploaded image bytes out of volumes. Prediction persistence stores metadata only.

## Cloud deployment options

These are packaging options for a privately hosted research instance. They are not a certified clinical deployment.

1. **Single VM with Compose.** Install Docker, copy the repository, set a strong `POSTGRES_PASSWORD` and `NEPHROAI_API_KEY`, restrict inbound ports, and run `docker compose up --build -d`. Put TLS on a reverse proxy in front of ports 3000, 8501, and 8050.
2. **Split services.** Build and push `backend`, `frontend`, `streamlit`, and `dash` images. Point `DATABASE_URL` at managed PostgreSQL. Set `CORS_ORIGINS` to the real browser origins. Keep Streamlit and Dash `NEPHROAI_API_BASE_URL` on the internal API URL.
3. **Managed container platforms.** Any host that can run the four application images plus PostgreSQL can serve the stack. Health checks: API `GET /health` and `GET /ready`, frontend `GET /`, Streamlit `GET /_stcore/health`.
4. **Observability.** Scrape the API `/metrics` endpoint from Prometheus. Keep metric labels free of UUIDs, image bytes, and PII.

Do not publish Postgres, Grafana, or MLflow on a public interface without authentication and network controls.

## Single-port hosted demo

Use this mode when one process must serve the React workbench and FastAPI together, for example a public research demo. It does not replace `docker-compose.yml`.

```bash
python3 scripts/serve_demo.py
```

The entrypoint:

1. Builds `frontend/` with `npm run build` when `frontend/dist` is missing
2. Defaults `DATABASE_URL` to SQLite at `backend/data/nephroai.db` when no external URL is set
3. Runs `alembic upgrade head`
4. Serves the SPA, `/api/v1/*`, `/health`, `/ready`, and `/metrics` on `$PORT` (default `8000`)

Browser navigations that send `Accept: text/html` receive the React app, including the System Health route at `/health`. JSON probes and API clients still hit FastAPI. Leave `NEPHROAI_MODEL_PATH` empty so `DemoModelAdapter` stays active with `mode: "demo"` and `research_only: true`. Uploaded images are validated in memory; persistence stores metadata only.

The hosted demo stays open with no sign-in. Each browser visit gets its own prediction and feedback history. Every visitor also sees the same read-only synthetic showcase runs for Cyst, Normal, Stone, and Tumor. Those showcase records are Demo Mode examples, not patient data, and visitors cannot add feedback to them. `POST /api/v1/evaluations` is disabled on the public demo so visitors cannot store fabricated metrics.

Equivalent process managers can run `python3 main.py` or `npm start` after `npm run build`.

## Local processes without Docker

See the root `README.md` for venv, npm, and per-client commands. Use SQLite locally. Point `DATABASE_URL` at PostgreSQL when you want Compose-equivalent persistence.
