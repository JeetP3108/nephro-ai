# NephroAI

Research-only medical AI model exploration and evaluation workbench.

FastAPI owns business logic, inference, validation, and persistence. React, Streamlit, and Plotly Dash will consume this API in later phases.

This project does **not** claim clinical validation, HIPAA compliance, FDA approval, or GxP certification. Predictions are for research exploration only.

## Current status

| Phase | Status | What exists |
| --- | --- | --- |
| 0 — Audit docs, architecture, Cursor rules | Complete | Architecture, model card, limitations, rules, task list |
| 1 — FastAPI backend, schema, tests | In progress | Lands in the following commit |
| 2–12 | Planned | See `docs/IMPLEMENTATION_PLAN.md` |

## Implemented in Phase 0

- Audit of [JeetP3108/Kidney-Disease-Classification-MLflow](https://github.com/JeetP3108/Kidney-Disease-Classification-MLflow)
- System architecture and Mermaid diagram
- Honest model card and limitations, including the legacy `scores.json` result of 54.7% validation accuracy and the missing prediction-time `1/255` rescale
- Cursor rules for architecture, frontend, backend, testing, and security
- `.env.example` with placeholders only

The legacy README exposed a DagsHub credential. That secret must be revoked and scrubbed. It is not copied here.

## Planned after Phase 1

- Phase 2: TensorFlow/VGG16 adapter and Grad-CAM behind the existing `ModelAdapter` contract
- Phase 3: React/TypeScript enterprise UI (`#18354A` / `#426C94`)
- Phase 4: Streamlit playground
- Phase 5: Plotly Dash evaluation analytics
- Phase 6: MLflow model registry
- Phase 7: Evaluation pipeline that stores real metrics only
- Phase 8: Prometheus and Grafana
- Phase 9: Docker and GitHub Actions
- Phase 10: Optional documentation-grounded RAG assistant
- Phase 11: Security and privacy hardening
- Phase 12: Portfolio packaging

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Implementation plan](docs/IMPLEMENTATION_PLAN.md)
- [Model card](docs/MODEL_CARD.md)
- [Limitations](docs/LIMITATIONS.md)
- [Task checklist](TASKS.md)

## Local configuration

```bash
cp .env.example .env
```

Use SQLite for local work. Point `DATABASE_URL` at PostgreSQL in production. Leave `MODEL_ARTIFACT_PATH` empty until a verified artifact exists; the API then serves the labeled demo adapter.

## License

MIT. See [LICENSE](LICENSE).
