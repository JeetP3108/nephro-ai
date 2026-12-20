# NephroAI frontend

React + TypeScript research workbench for the FastAPI backend.

## Setup

```bash
cp .env.example .env
npm install
npm run dev
```

The dev server runs on `http://localhost:5173` and proxies `/api`, `/health`, and `/ready` to `http://localhost:8000`.

## Checks

```bash
npm run typecheck
npm run lint
npm test
npm run build
```

This UI is research-only. It displays API `mode`, `research_only`, and review status labels and never invents evaluation metrics.
