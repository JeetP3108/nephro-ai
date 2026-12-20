# NephroAI

Research-only medical AI model exploration and evaluation workbench.

FastAPI owns business logic, inference, validation, and persistence. The React/TypeScript workbench consumes this API. Streamlit and Plotly Dash remain later-phase clients.

This project does **not** claim clinical validation, HIPAA compliance, FDA approval, or GxP certification. Predictions are for research exploration only.

## Current status

| Phase | Status | What exists |
| --- | --- | --- |
| 0 — Audit docs, architecture, Cursor rules | Complete | Architecture, model card, limitations, rules, task list |
| 1 — FastAPI backend, schema, tests | Complete | API, Alembic migration, demo adapter, pytest suite |
| 2 — TensorFlow / VGG16 and Grad-CAM | Planned | Adapter swap behind the existing API contract |
| 3 — React / TypeScript enterprise UI | Complete | Vite workbench, typed API client, Vitest suite |
| 4–12 | Planned | See `docs/IMPLEMENTATION_PLAN.md` |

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
- Endpoints: `/health`, `/ready`, `/api/v1/models`, `/api/v1/predict`, `/api/v1/predictions`, `/api/v1/evaluation`, `/api/v1/feedback`, `/api/v1/system/stats`
- Prediction persistence stores metadata only (SHA-256, format, dimensions, byte size)
- Evaluation endpoints return stored runs or an honest empty state
- Pytest coverage on SQLite; `ruff check` clean

No verified trained artifact is loaded in this release. Demo outputs are deterministic digest-derived values for API exploration. They are not clinical accuracy.

### Phase 3

- Vite + React + strict TypeScript workbench using `#18354A` and `#426C94`
- Pages for overview, model explorer, evaluation, registry, history, feedback, health, and docs
- Typed client matching FastAPI Pydantic schemas, TanStack Query, and React Hook Form + Zod
- Honest empty evaluation states, research-only disclaimers, and a persistent Demo Mode badge
- Vitest + React Testing Library coverage for API errors, explorer rendering, feedback validation, and empty evaluation

## Planned after Phase 3

- Phase 2: TensorFlow/VGG16 adapter and Grad-CAM behind the existing `ModelAdapter` contract
- Phase 4: Streamlit playground
- Phase 5: Plotly Dash evaluation analytics
- Phase 6: MLflow model registry
- Phase 7: Evaluation pipeline that stores real metrics only
- Phase 8: Prometheus and Grafana
- Phase 9: Docker and GitHub Actions
- Phase 10: Optional documentation-grounded RAG assistant
- Phase 11: Security and privacy hardening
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

Use SQLite for local work. Point `DATABASE_URL` at PostgreSQL in production. Leave `MODEL_ARTIFACT_PATH` empty until a verified artifact exists; the API then serves the labeled demo adapter.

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

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Implementation plan](docs/IMPLEMENTATION_PLAN.md)
- [Model card](docs/MODEL_CARD.md)
- [Limitations](docs/LIMITATIONS.md)
- [Task checklist](TASKS.md)

## License

MIT. See [LICENSE](LICENSE).
