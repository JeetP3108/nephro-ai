# NephroAI Architecture

NephroAI is a research-only medical AI model exploration and evaluation workbench. FastAPI owns business logic, inference, validation, and persistence. Later clients consume that API.

This document describes the target system. Phases 0, 1, 3, 4, and 5 implement the audit docs, Cursor rules, FastAPI backend, React/TypeScript workbench, Streamlit playground, and Plotly Dash analytics. MLflow, Prometheus/Grafana, Docker, and GitHub Actions are planned.

## Design principles

- FastAPI is the single source of truth.
- React, Streamlit, and Plotly Dash never run models or write the database directly.
- A swappable `ModelAdapter` keeps API contracts stable when TensorFlow/VGG16 + Grad-CAM lands in Phase 2.
- If no verified trained artifact is loaded, the API serves an explicitly labeled `DemoModelAdapter` (`mode: "demo"`, `research_only: true`).
- Uploaded images are validated in memory. Persistence stores metadata only (SHA-256, format, dimensions, byte size). Raw bytes are not retained by default.
- Evaluation endpoints return stored runs or an honest empty state. Metrics are never fabricated.
- The product is research-only. It is not a diagnostic device and makes no HIPAA, FDA, or GxP claims.

## System diagram

```mermaid
flowchart TB
  subgraph clients [Later-phase clients]
    React["React / TypeScript enterprise UI<br/>#18354A / #426C94"]
    Streamlit["Streamlit playground"]
    Dash["Plotly Dash evaluation analytics"]
    RAG["Optional Phase 10 RAG assistant"]
  end

  subgraph api [FastAPI — single source of truth]
    Gateway["HTTP API v1<br/>validation, CORS, X-Request-ID"]
    Adapter["ModelAdapter interface"]
    Demo["DemoModelAdapter<br/>mode=demo, research_only=true"]
    TF["Phase 2: TensorFlow VGG16 + Grad-CAM"]
    Loader["ModelRegistryLoader<br/>cache once per worker"]
  end

  subgraph data [Persistence and MLOps]
    PG[(PostgreSQL)]
    Alembic["Alembic migrations"]
    MLflow["MLflow model registry"]
  end

  subgraph ops [Planned operations]
    Prom["Prometheus"]
    Graf["Grafana"]
    Docker["Docker"]
    GHA["GitHub Actions"]
  end

  React --> Gateway
  Streamlit --> Gateway
  Dash --> Gateway
  RAG --> Gateway
  Gateway --> Adapter
  Loader --> Adapter
  Adapter --> Demo
  Adapter --> TF
  Gateway --> PG
  Alembic --> PG
  TF --> MLflow
  Gateway --> Prom
  Prom --> Graf
  Docker --> Gateway
  GHA --> Docker
```

## Runtime components

### FastAPI backend (Phase 1)

| Area | Responsibility |
| --- | --- |
| `app/core` | Environment settings, JSON logging, request correlation IDs, CORS, upload validators |
| `app/db` | SQLAlchemy 2.0 models and session management |
| `app/ml` | `ModelAdapter`, `DemoModelAdapter`, `ModelRegistryLoader` |
| `app/api/v1` | Health, models, predict, predictions, evaluation, feedback, system stats |
| `migrations/` | Alembic schema history |

Production persistence is PostgreSQL. Pytest uses SQLite so the suite needs no external services.

### Model serving

```text
request image bytes
  -> Pillow validation (format, integrity, size, dimensions)
  -> SHA-256 digest
  -> ModelAdapter.predict(...)
  -> persist metadata only
  -> return labeled research-only result
```

`ModelRegistryLoader` selects the adapter at process start:

1. If `MODEL_ARTIFACT_PATH` points at a verified trained artifact, Phase 2 will load TensorFlow/VGG16.
2. Otherwise the process loads `DemoModelAdapter`. Demo scores are deterministic functions of the image digest. They are not clinical accuracy.

### Planned clients

| Client | Role | Status |
| --- | --- | --- |
| React / TypeScript | Enterprise workbench UI using `#18354A` and `#426C94` | Implemented (Phase 3) |
| Streamlit | Interactive playground for researchers | Implemented (Phase 4) |
| Plotly Dash | Evaluation analytics | Implemented (Phase 5) |
| RAG assistant | Documentation-grounded helper over project docs | Optional (Phase 10) |

Streamlit (`streamlit_app/`) and Plotly Dash (`dash_app/`) call FastAPI over HTTP using `NEPHROAI_API_BASE_URL`. They do not import backend models, open the database, or load weights.

### Planned platform services

| Service | Role | Status |
| --- | --- | --- |
| PostgreSQL | Production database | Schema ready; local default is SQLite |
| MLflow | Experiment tracking and model registry | Planned (Phase 6) |
| Prometheus / Grafana | Metrics and dashboards | Planned (Phase 8) |
| Docker | Reproducible runtime | Planned (Phase 9) |
| GitHub Actions | Lint, test, and delivery | Planned (Phase 9) |

## Data model (Phase 1)

- `ModelVersion` — registered adapter identity and research-only metadata
- `Prediction` — inference metadata, threshold, review status, latency; no raw image
- `EvaluationRun` — stored evaluation results when a real run exists
- `ResearcherFeedback` — categorized notes linked to a prediction
- `AuditEvent` — request-scoped operational events without image bytes or PII

All primary keys are UUIDs. Timestamps are UTC.

## Request path

1. Client sends `X-Request-ID` or the API generates one.
2. CORS and upload validators run before inference.
3. The cached adapter produces a labeled result.
4. Prediction metadata and an audit event are stored.
5. The response repeats `X-Request-ID` and research-only flags.

## Out of scope for Phases 0–1

- Loading the legacy `model.h5` artifact
- Grad-CAM overlays
- React, Streamlit, or Dash applications
- MLflow registry wiring
- Prometheus/Grafana
- Docker Compose and GitHub Actions pipelines
- Any claim of clinical validation
