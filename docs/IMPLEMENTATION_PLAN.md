# NephroAI Implementation Plan

Phased roadmap for a research-only medical AI exploration and evaluation workbench. FastAPI remains the single source of truth in every phase.

## Phase 0 — Audit docs, architecture, and Cursor rules

- Audit `JeetP3108/Kidney-Disease-Classification-MLflow`
- Write architecture, model card, limitations, and implementation plan
- Add Cursor rules for architecture, frontend, backend, testing, and security
- Add `TASKS.md`, `.env.example`, `.gitignore`, and README

## Phase 1 — Modular FastAPI backend, schema, and tests

- FastAPI app with settings, JSON logging, `X-Request-ID`, CORS, and upload validation
- SQLAlchemy 2.0 models and Alembic initial migration
- Swappable `ModelAdapter` with labeled `DemoModelAdapter`
- API v1 for health, models, predict, predictions, evaluation, feedback, and stats
- Pytest suite on SQLite; `ruff check` clean

## Phase 2 — TensorFlow / VGG16 adapter and Grad-CAM

- Implement a real `ModelAdapter` for a verified VGG16 artifact
- Apply the same preprocessing used at training time, including `1/255` rescaling
- Add Grad-CAM overlays without changing public API contracts
- Keep `DemoModelAdapter` as the fallback when no verified artifact is loaded
- Provide a held-out evaluation runner that stores real metrics only
- Status: implemented in `ml/` and the FastAPI adapter/loader

## Phase 3 — React / TypeScript enterprise UI

- Strict TypeScript workbench using `#18354A` and `#426C94`
- Consume FastAPI for models, prediction, history, feedback, and stats
- Display research-only and demo labels from the API

## Phase 4 — Streamlit playground

- Researcher playground that calls FastAPI
- Upload, threshold, and review-status exploration
- No local model execution
- Implemented in `streamlit_app/`

## Phase 5 — Plotly Dash evaluation analytics

- Dash views over stored evaluation runs
- Honest empty states when no runs exist
- Confusion matrix and related charts only from persisted results
- Implemented in `dash_app/`

## Phase 6 — MLflow registry integration

- Register verified models and load them through `ModelRegistryLoader`
- Record lineage from training run to served `ModelVersion`
- Do not treat registry presence as clinical validation
- Status: implemented in `ml/mlflow_tracking.py` with optional runtime configuration

## Phase 7 — Evaluation pipeline

- Repeatable evaluation jobs that write `EvaluationRun` rows
- Store real metrics, sample counts, and confusion matrices
- Keep training and evaluation preprocessing identical
- The Phase 2 held-out runner (`ml/evaluate.py` + `POST /api/v1/evaluations`) covers the core persistence path

## Phase 8 — Prometheus and Grafana

- Expose request, latency, and error metrics at `GET /metrics`
- Dashboards for API health, inference latency, prediction volume, review flags, and upload rejections
- No image bytes, PII, or raw UUIDs in metric labels
- Status: implemented in FastAPI instrumentation and `observability/`

## Phase 9 — Security and responsible AI hardening

- Security headers, strict configurable CORS, and in-memory rate limiting
- Optional `NEPHROAI_API_KEY` guard for predict and write endpoints
- Upload, decompression-bomb, magic-byte, and audit-event hardening
- Document the threat model, zero-retention guarantees, and non-clinical boundaries
- Status: implemented in FastAPI middleware, validators, `docs/SECURITY.md`, and `docs/RESPONSIBLE_AI.md`

## Phase 10 — Docker and GitHub Actions

- Container images for the API and later clients
- CI for `ruff`, `pytest`, and later frontend checks
- Production `DATABASE_URL` pointing at PostgreSQL

## Phase 11 — Optional documentation-grounded RAG assistant

- Assistant that answers from project docs, model card, and limitations
- Must refuse to invent metrics or clinical claims
- Optional; not required for the core workbench

## Phase 12 — Portfolio packaging

- README, demo script, and architecture walkthrough for Full-Stack AI / Associate AI Applications Engineer review
- Separate implemented features from planned work
- No fabricated results
