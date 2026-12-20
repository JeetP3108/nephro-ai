# NephroAI frontend

React + TypeScript research workbench for the FastAPI backend.

## Setup

```bash
cp .env.example .env
npm install
npm run dev
```

The dev server runs on `http://localhost:5173` and proxies `/api` to `http://localhost:8000`. Direct navigation to `/health` serves the React System Health page. The client reads API probes from `/api/v1/health` and `/api/v1/ready`.

## Checks

```bash
npm run typecheck
npm run lint
npm test
npm run build
npx playwright install chromium
npm run test:e2e
```

This UI is research-only. It displays API `mode`, `research_only`, and review status labels and never invents evaluation metrics.
