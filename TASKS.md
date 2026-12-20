# NephroAI Tasks

Checklist for Phases 0–12. Phase 0 is complete in this commit. Later phases stay open until their code lands.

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

- [ ] Scaffold `backend/` with FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic
- [ ] Add settings, JSON logging, `X-Request-ID`, CORS, and upload validators
- [ ] Add ORM models and initial Alembic migration
- [ ] Add `ModelAdapter`, `DemoModelAdapter`, and `ModelRegistryLoader`
- [ ] Implement health, models, predict, predictions, evaluation, feedback, and stats endpoints
- [ ] Add pytest coverage for success and failure paths
- [ ] Pass `pytest` and `ruff check`

## Phase 2 — TensorFlow / VGG16 and Grad-CAM

- [ ] Load a verified VGG16 artifact behind `ModelAdapter`
- [ ] Match training preprocessing, including `1/255` rescaling
- [ ] Add Grad-CAM without changing API contracts

## Phase 3 — React / TypeScript enterprise UI

- [ ] Build the `#18354A` / `#426C94` workbench against FastAPI

## Phase 4 — Streamlit playground

- [ ] Add a Streamlit client that consumes FastAPI

## Phase 5 — Plotly Dash evaluation analytics

- [ ] Add Dash charts over stored evaluation runs only

## Phase 6 — MLflow registry

- [ ] Register and load verified models through the registry

## Phase 7 — Evaluation pipeline

- [ ] Persist real evaluation runs, metrics, and confusion matrices

## Phase 8 — Prometheus and Grafana

- [ ] Export API metrics and build dashboards

## Phase 9 — Docker and GitHub Actions

- [ ] Containerize services and add CI for lint and tests

## Phase 10 — Optional documentation-grounded RAG assistant

- [ ] Answer from project docs only; refuse invented metrics

## Phase 11 — Security and privacy hardening

- [ ] Production CORS, secret handling, and retention review

## Phase 12 — Portfolio packaging

- [ ] Demo script and review notes that separate implemented vs planned work
