# NephroAI Tasks

Checklist for Phases 0–12. Phases 0–9, 11, and 12 are complete. Optional later work stays open until its code lands.

## Phase 0 — Audit docs, architecture, and Cursor rules

- [x] Audit `JeetP3108/Kidney-Disease-Classification-MLflow`
- [x] Add `.cursor/rules/architecture.mdc`
- [x] Add `.cursor/rules/frontend.mdc`
- [x] Add `.cursor/rules/backend.mdc`
- [x] Add `.cursor/rules/testing.mdc`
- [x] Add `.cursor/rules/security.mdc`
- [x] Write `docs/ARCHITECTURE.md` with Mermaid system diagram
- [x] Write `docs/IMPLEMENTATION_PLAN.md` for Phases 0–12
- [x] Write `docs/MODEL_CARD.md` from the legacy audit
- [x] Write `docs/LIMITATIONS.md` from the legacy audit
- [x] Add `TASKS.md`, `.env.example`, `.gitignore`, and `README.md`

## Phase 1 — FastAPI backend, schema, and tests

- [x] Scaffold `backend/` with FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic
- [x] Add settings, JSON logging, `X-Request-ID`, CORS, and upload validators
- [x] Add ORM models and initial Alembic migration
- [x] Add `ModelAdapter`, `DemoModelAdapter`, and `ModelRegistryLoader`
- [x] Implement health, models, predict, predictions, evaluation, feedback, and stats endpoints
- [x] Add pytest coverage for success and failure paths
- [x] Pass `pytest` and `ruff check`

## Phase 2 — TensorFlow / VGG16 and Grad-CAM

- [x] Load a verified VGG16 artifact behind `ModelAdapter`
- [x] Match training preprocessing, including `1/255` rescaling
- [x] Add Grad-CAM without changing API contracts
- [x] Keep `DemoModelAdapter` as the fallback and never fabricate Grad-CAM in Demo Mode
- [x] Add a held-out evaluation runner and `POST /api/v1/evaluations`

## Phase 3 — React / TypeScript enterprise UI

- [x] Scaffold `frontend/` with Vite, React, strict TypeScript, Tailwind, and the `#18354A` / `#426C94` design system
- [x] Add typed FastAPI client contracts, TanStack Query, and React Router workspace pages
- [x] Implement Overview, Model Explorer, Evaluation, Registry, History, Feedback, Health, and Docs
- [x] Show research-only, demo-mode, and honest empty evaluation states from the API
- [x] Add Vitest + React Testing Library coverage and pass typecheck, lint, test, and build

## Phase 4 — Streamlit playground

- [x] Add a Streamlit client that consumes FastAPI
- [x] Add typed `httpx` client, synthetic in-memory samples, thresholded prediction, and researcher feedback
- [x] Show Demo Mode, research-only labels, session comparison, and backend history
- [x] Add pytest coverage and pass `ruff check`

## Phase 5 — Plotly Dash evaluation analytics

- [x] Add Dash charts over stored evaluation runs only
- [x] Add operational KPI cards, latency/confidence charts, and a filterable predictions table
- [x] Show an honest empty state when no verified held-out evaluation runs exist
- [x] Display researcher feedback agreement/disagreement signals
- [x] Add pytest coverage and pass `ruff check`

## Phase 6 — MLflow registry

- [x] Register and load verified models through the registry
- [x] Log evaluation parameters, metrics, confusion-matrix artifacts, and model-card metadata
- [x] Expose read-only MLflow status that degrades when tracking is unconfigured

## Phase 7 — Evaluation pipeline

- [x] Persist real evaluation runs, metrics, and confusion matrices

## Phase 8 — Prometheus and Grafana

- [x] Export low-cardinality API metrics at `GET /metrics`
- [x] Add Prometheus scrape config and a pre-provisioned Grafana dashboard
- [x] Keep image bytes, PII, and raw UUIDs out of metric labels

## Phase 9 — Security and responsible AI hardening

- [x] Add security headers and strict configurable CORS
- [x] Add configurable in-memory rate limiting for predict and write endpoints
- [x] Add an optional constant-time `X-API-Key` guard, disabled when unset
- [x] Harden upload, decompression-bomb, magic-byte, and audit-event coverage
- [x] Document the threat model, zero-retention guarantees, and research-only boundaries

## Phase 11 — GitHub Actions CI/CD, Playwright E2E, and `/health` route fix

- [x] Keep React System Health as a UI route in Vite and Nginx while FastAPI `/health` and `/ready` stay intact
- [x] Add same-origin `/api/v1/health` and `/api/v1/ready` aliases for the React client
- [x] Add Playwright E2E coverage for overview, theme persistence, explorer prediction/Grad-CAM/feedback, history, empty evaluation, and System Health
- [x] Add GitHub Actions jobs for Python, frontend, E2E, and Docker Compose builds

## Phase 12 — Dockerfiles, Compose, and deployment guide

- [x] Add multi-stage Dockerfiles and `.dockerignore` files with non-root users and healthchecks
- [x] Add root `docker-compose.yml` for PostgreSQL, FastAPI, React, Streamlit, and Dash
- [x] Add optional `observability` and `mlflow` Compose profiles
- [x] Drive configuration from `.env` / `.env.example` with labeled local-dev defaults
- [x] Write `docs/DEPLOYMENT.md` and update the README quickstart

## Optional later work

- [ ] Documentation-grounded RAG assistant that answers from project docs only
- [ ] Portfolio demo script and review notes that separate implemented vs planned work
