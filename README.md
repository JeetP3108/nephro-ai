# NephroAI

Research-only medical AI model exploration and evaluation workbench.

FastAPI owns business logic, inference, validation, and persistence. The React/TypeScript workbench, Streamlit playground, and Plotly Dash analytics dashboard consume this API.

This project does **not** claim clinical validation, HIPAA compliance, FDA approval, or GxP certification. Predictions are for research exploration only.

## Current status

| Phase | Status | What exists |
| --- | --- | --- |
| 0 — Audit docs, architecture, Cursor rules | Complete | Architecture, model card, limitations, rules, task list |
| 1 — FastAPI backend, schema, tests | Complete | API, Alembic migration, demo adapter, pytest suite |
| 2 — TensorFlow / VGG16 and Grad-CAM | Complete | Shared preprocessing, real adapter, Grad-CAM, held-out evaluation runner |
| 3 — React / TypeScript enterprise UI | Complete | Vite workbench, typed API client, Vitest suite |
| 4 — Streamlit playground | Complete | FastAPI client, synthetic samples, session comparison |
| 5 — Plotly Dash evaluation analytics | Complete | Operational charts, honest evaluation empty states, feedback signals |
| 6 — MLflow experiment tracking and registry | Complete | Optional tracking, research lifecycle tags, read-only status |
| 7 — Evaluation pipeline | Complete | Held-out runner stores real metrics only |
| 8 — Prometheus and Grafana | Complete | `/metrics`, scrape config, pre-provisioned dashboard |
| 9 — Security and responsible AI | Complete | Headers, rate limits, optional API key, upload/audit hardening |
| 10–12 | Planned | See `docs/IMPLEMENTATION_PLAN.md` |

## Implemented in Phases 0–1

### Phase 0

- Audit of [JeetP3108/Kidney-Disease-Classification-MLflow](https://github.com/JeetP3108/Kidney-Disease-Classification-MLflow)
- System architecture and Mermaid diagram
- Honest model card and limitations, including the legacy `scores.json` result of 54.7% validation accuracy and the missing prediction-time `1/255` rescale
- Cursor rules for architecture, frontend, backend, testing, and security

The legacy README exposed a DagsHub credential. That secret must be revoked and scrubbed. It is not copied here.

### Phase 1

- FastAPI backend with env settings, JSON logs, `X-Request-ID`, CORS, and Pillow upload validation
- SQLAlchemy 2.0 models and an initial Alembic migration
- Swappable `ModelAdapter` with a labeled `DemoModelAdapter` (`mode: "demo"`, `research_only: true`)
- Endpoints: `/health`, `/ready`, `/api/v1/models`, `/api/v1/predict`, `/api/v1/predictions`, `/api/v1/evaluation`, `/api/v1/evaluations`, `/api/v1/feedback`, `/api/v1/system/stats`, `/api/v1/system/mlflow`
- Prediction persistence stores metadata only (SHA-256, format, dimensions, byte size)
- Evaluation endpoints return stored runs or an honest empty state
- Pytest coverage on SQLite; `ruff check` clean

If `NEPHROAI_MODEL_PATH` is empty, the API serves the labeled demo adapter. Demo outputs are deterministic digest-derived values for API exploration. They are not clinical accuracy.

### Phase 3

- Vite + React + strict TypeScript workbench using `#18354A` and `#426C94`
- Pages for overview, model explorer, evaluation, registry, history, feedback, health, and docs
- Typed client matching FastAPI Pydantic schemas, TanStack Query, and React Hook Form + Zod
- Honest empty evaluation states, research-only disclaimers, and a persistent Demo Mode badge
- Vitest + React Testing Library coverage for API errors, explorer rendering, feedback validation, and empty evaluation

### Phase 4

- Streamlit experimentation playground in `streamlit_app/`
- Typed `httpx` client for FastAPI using `NEPHROAI_API_BASE_URL`
- JPEG/PNG/WebP upload plus in-memory synthetic research test patterns
- Model selector, confidence threshold, live prediction, probability chart, and researcher feedback
- Session comparison table and recent backend prediction history
- Persistent Demo Mode / API readiness badges and a research-only disclaimer

### Phase 5

- Plotly Dash dashboard in `dash_app/`
- Operational KPI cards, confidence and latency distributions, review-flag breakdown, and a filterable predictions table
- Evaluation and model comparison charts only when FastAPI stores verified held-out runs
- Honest empty state when no evaluation metrics exist: metrics are never fabricated
- Researcher feedback agreement/disagreement signals from `GET /api/v1/feedback`

### Phase 2

- Shared `ml/preprocessing.py` resizes to `224×224×3` RGB and scales by `1/255.0` for training, evaluation, and inference
- `TensorFlowVGG16Adapter` loads a verified `.keras`/`.h5` checkpoint from `NEPHROAI_MODEL_PATH` or an MLflow model URI
- Missing checkpoints or TensorFlow fall back to `DemoModelAdapter` with a log warning
- `POST /api/v1/predict` accepts `include_gradcam` (default `false`) and returns in-memory overlays only for a convolutional checkpoint
- Demo Mode returns `gradcam: null` and never fabricates a heatmap
- `ml/evaluate.py` computes real held-out metrics and can `POST /api/v1/evaluations`

### Phase 6

- `ml/mlflow_tracking.py` logs parameters, metrics, confusion-matrix artifacts, and model-card metadata
- Local `file://` stores and remote `MLFLOW_TRACKING_URI` servers are supported with no hardcoded credentials
- Registered versions use research lifecycle tags `research-candidate` and `archived`
- `GET /api/v1/system/mlflow` reports read-only tracking status and degrades when MLflow is unconfigured

### Phase 8

- FastAPI exposes `GET /metrics` in Prometheus text format
- Low-cardinality series cover HTTP traffic, inference latency, predictions, upload rejections, feedback, and adapter readiness
- Metric labels use normalized route templates and never include raw UUIDs, image bytes, or PII
- `observability/prometheus/prometheus.yml` scrapes the API
- Grafana datasource and dashboard JSON are pre-provisioned under `observability/grafana/provisioning/`

### Phase 9

- Security headers and a strict configurable CORS allow-list
- In-memory sliding-window rate limiting for predict and write endpoints, returning HTTP 429 with `Retry-After`
- Optional `NEPHROAI_API_KEY` guard, disabled when unset so local demos stay frictionless
- Pillow decompression-bomb limits, magic-byte checks, and audit events for prediction, feedback, evaluation, upload rejection, and auth rejection
- Threat model and responsible-AI boundaries in `docs/SECURITY.md` and `docs/RESPONSIBLE_AI.md`

## Planned after Phase 9

- Phase 10: Docker and GitHub Actions
- Phase 11: Optional documentation-grounded RAG assistant
- Phase 12: Portfolio packaging

## Run the backend

```bash
cp .env.example .env
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload --app-dir .
```

```bash
cd backend
pytest
ruff check .
```

Use SQLite for local work. Point `DATABASE_URL` at PostgreSQL in production. Leave `NEPHROAI_MODEL_PATH` empty until a verified artifact exists; the API then serves the labeled demo adapter.

Prometheus can scrape `http://localhost:8000/metrics`. See `observability/README.md` for the Grafana dashboard. Leave `NEPHROAI_API_KEY` empty unless you want write endpoints to require `X-API-Key`.

Install TensorFlow only when serving or evaluating a real checkpoint:

```bash
cd backend
pip install -e ".[dev,ml]"
cd ../ml
pip install -e ".[dev]"
```

Run a held-out evaluation after the backend is up:

```bash
python -m ml.evaluate \
  --checkpoint /path/to/model.keras \
  --dataset /path/to/held-out \
  --submit-url http://localhost:8000
```

## Run the frontend

Start the backend first, then:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

The Vite dev server proxies `/api`, `/health`, and `/ready` to `http://localhost:8000`. Set `VITE_API_BASE_URL` when the UI is served from a different origin.

```bash
cd frontend
npm run typecheck
npm run lint
npm test
npm run build
```

## Run the Streamlit playground

Start the backend first, then:

```bash
cd streamlit_app
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
export NEPHROAI_API_BASE_URL=http://localhost:8000
streamlit run app.py
```

The playground listens on `http://localhost:8501`. Reviewers can load a synthetic research test pattern and run a prediction without a CT scan.

```bash
cd streamlit_app
pytest
ruff check .
```

## Run the Plotly Dash dashboard

Start the backend first, then:

```bash
cd dash_app
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
export NEPHROAI_API_BASE_URL=http://localhost:8000
python app.py
```

The dashboard listens on `http://localhost:8050`. Operational charts use stored prediction measurements. Evaluation charts appear only when FastAPI returns stored held-out runs.

```bash
cd dash_app
pytest
ruff check .
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Implementation plan](docs/IMPLEMENTATION_PLAN.md)
- [Model card](docs/MODEL_CARD.md)
- [Limitations](docs/LIMITATIONS.md)
- [Security](docs/SECURITY.md)
- [Responsible AI](docs/RESPONSIBLE_AI.md)
- [Observability](observability/README.md)
- [Task checklist](TASKS.md)

## License

MIT. See [LICENSE](LICENSE).
