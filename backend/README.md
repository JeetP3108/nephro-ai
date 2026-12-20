# NephroAI backend

FastAPI service for research-only model exploration. See the repository root README for setup.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload --app-dir .
pytest
ruff check .
```
