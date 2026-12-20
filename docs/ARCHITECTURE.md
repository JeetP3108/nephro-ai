# NephroAI Architecture

NephroAI is a research-only medical AI model exploration and evaluation workbench. FastAPI owns business logic, inference, validation, and persistence. Later clients consume that API.

This document describes the target system. Phases 0–9 implement the audit docs, Cursor rules, FastAPI backend, TensorFlow/VGG16 adapter with Grad-CAM, React/TypeScript workbench, Streamlit playground, Plotly Dash analytics, held-out evaluation runner, MLflow tracking, Prometheus/Grafana observability, and security / responsible-AI hardening. Phases 11–12 add GitHub Actions, Playwright E2E coverage, and Docker Compose packaging.

## Design principles

- FastAPI is the single source of truth.
- React, Streamlit, and Plotly Dash never run models or write the database directly.
- A swappable `ModelAdapter` keeps API contracts stable across `DemoModelAdapter` and `TensorFlowVGG16Adapter`.
- If no verified trained artifact is loaded, the API serves an explicitly labeled `DemoModelAdapter` (`mode: "demo"`, `research_only: true`).
- Training, evaluation, and inference share `ml/preprocessing.py`: `224×224×3` RGB and `1/255.0` rescale.
- Uploaded images are validated in memory. Persistence stores metadata only (SHA-256, format, dimensions, byte size). Raw bytes and Grad-CAM overlays are not retained.
- Evaluation endpoints return stored runs or an honest empty state. Metrics are never fabricated.
- Grad-CAM overlays are computed in memory for a loaded convolutional checkpoint. Demo Mode returns `gradcam: null`.
- MLflow tracking is optional and configured through the environment. Registry presence is not clinical validation.
- The product is research-only. It is not a diagnostic device and makes no HIPAA, FDA, or GxP claims.

## System diagram

```mermaid
flowchart TB
  subgraph clients [Clients]
    React["React / TypeScript enterprise UI<br/>#18354A / #426C94"]
    Streamlit["Streamlit playground"]
    Dash["Plotly Dash evaluation analytics"]
    RAG["Optional Phase 10 RAG assistant"]
  end

  subgraph api [FastAPI — single source of truth]
    Gateway["HTTP API v1<br/>validation, CORS, X-Request-ID"]
    Adapter["ModelAdapter interface"]
    Demo["DemoModelAdapter<br/>mode=demo, research_only=true"]
    TF["TensorFlowVGG16Adapter<br/>mode=model, Grad-CAM on request"]
    Loader["ModelRegistryLoader<br/>cache once per worker"]
  end

  subgraph mlpkg [Shared ML package]
    Prep["ml/preprocessing.py<br/>224×224 RGB, 1/255"]
    GradCAM["ml/gradcam.py"]
    Eval["ml/evaluate.py"]
  end

  subgraph data [Persistence and MLOps]
    PG[(PostgreSQL)]
    Alembic["Alembic migrations"]
    MLflow["MLflow tracking and registry"]
  end

  subgraph ops [Operations]
    Prom["Prometheus"]
    Graf["Grafana"]
    Docker["Docker Compose"]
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
  TF --> Prep
  TF --> GradCAM
  Eval --> Prep
  Eval --> Gateway
  Gateway --> PG
  Alembic --> PG
  TF --> MLflow
  Eval --> MLflow
  Gateway --> Prom
  Prom --> Graf
  Docker --> Gateway
  GHA --> Docker
```

## Runtime components

### FastAPI backend

| Area | Responsibility |
| --- | --- |
| `app/core` | Environment settings, JSON logging, request correlation IDs, CORS, security headers, rate limits, optional API key guard, upload validators, Prometheus metrics |
| `app/db` | SQLAlchemy 2.0 models and session management |
| `app/ml` | `ModelAdapter`, `DemoModelAdapter`, `TensorFlowVGG16Adapter`, `ModelRegistryLoader` |
| `app/api/v1` | Health, models, predict, predictions, evaluation, feedback, system stats, MLflow status |
| `GET /metrics` | Prometheus text exposition with low-cardinality labels |
| `migrations/` | Alembic schema history |

Production persistence is PostgreSQL. Pytest uses SQLite so the suite needs no external services.

### Shared ML package (`ml/`)

| Module | Responsibility |
| --- | --- |
| `preprocessing.py` | Single resize/RGB/`1/255.0` path for training, evaluation, and inference |
| `gradcam.py` | In-memory Grad-CAM heatmaps and PNG/base64 overlays |
| `evaluate.py` | Held-out `Normal/` + `Tumor/` evaluation, metrics, optional MLflow log and FastAPI submit |
| `mlflow_tracking.py` | Local `file://` or remote tracking, artifact logging, research lifecycle tags |

### Model serving

```text
request image bytes
  -> Pillow validation (format, integrity, size, dimensions)
  -> SHA-256 digest
  -> shared 224×224 RGB + 1/255.0 preprocessing
  -> ModelAdapter.predict(..., include_gradcam=...)
  -> persist metadata only
  -> return labeled research-only result
```

`ModelRegistryLoader` selects the adapter at process start:

1. If `NEPHROAI_MODEL_PATH` (or legacy `MODEL_ARTIFACT_PATH`) points at a verified `.keras`/`.h5` checkpoint, or `NEPHROAI_MLFLOW_MODEL_URI` is set, and TensorFlow can load it, the process serves `TensorFlowVGG16Adapter` (`mode: "model"`).
2. Otherwise the process loads `DemoModelAdapter` and logs a warning. Demo scores are deterministic functions of the image digest. They are not clinical accuracy.
3. `POST /api/v1/predict` accepts `include_gradcam` (default `false`). Demo Mode returns `gradcam: null` and a notice that Grad-CAM is never fabricated.

### Clients

| Client | Role | Status |
| --- | --- | --- |
| React / TypeScript | Enterprise workbench UI using `#18354A` and `#426C94` | Implemented (Phase 3) |
| Streamlit | Interactive playground for researchers | Implemented (Phase 4) |
| Plotly Dash | Evaluation analytics | Implemented (Phase 5) |
| RAG assistant | Documentation-grounded helper over project docs | Optional (Phase 10) |

Streamlit (`streamlit_app/`) and Plotly Dash (`dash_app/`) call FastAPI over HTTP using `NEPHROAI_API_BASE_URL`. They do not import backend models, open the database, or load weights. React and Streamlit can request Grad-CAM and render the overlay or the honest Demo Mode notice returned by the API.

### Platform services

| Service | Role | Status |
| --- | --- | --- |
| PostgreSQL | Production database | Schema ready; local default is SQLite |
| MLflow | Experiment tracking and model registry | Implemented (Phase 6); optional at runtime |
| Prometheus / Grafana | Metrics and dashboards | Implemented (Phase 8) |
| Security / responsible AI | Headers, rate limits, optional API key, upload hardening, audit docs | Implemented (Phase 9) |
| Docker | Reproducible runtime | Implemented (Phase 12) |
| GitHub Actions | Lint, test, E2E, and image builds | Implemented (Phase 11) |

## Data model

- `ModelVersion` — registered adapter identity and research-only metadata
- `Prediction` — inference metadata, threshold, review status, latency; no raw image or Grad-CAM overlay
- `EvaluationRun` — stored evaluation results, confusion matrix, dataset SHA-256, and provenance when a real run exists
- `ResearcherFeedback` — categorized notes linked to a prediction
- `AuditEvent` — request-scoped operational events without image bytes or PII

All primary keys are UUIDs. Timestamps are UTC.

## Request path

1. Client sends `X-Request-ID` or the API generates one.
2. CORS, security headers, optional API key checks, rate limits, and upload validators run before inference.
3. The cached adapter produces a labeled result. Optional Grad-CAM stays in the response only.
4. Prediction metadata and an audit event are stored. Raw image bytes are discarded.
5. The response repeats `X-Request-ID` and research-only flags.

## Out of scope for the current release

- Any claim of clinical validation, HIPAA compliance, FDA approval, or GxP certification
- Optional documentation-grounded RAG assistant and portfolio packaging
