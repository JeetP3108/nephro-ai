# NephroAI Plotly Dash analytics

Research-only evaluation and operational analytics client. This app calls FastAPI over HTTP. It does not load models, write the database, or fabricate evaluation metrics.

```bash
cd dash_app
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
export NEPHROAI_API_BASE_URL=http://localhost:8000
python app.py
```

The dashboard listens on `http://localhost:8050`.

```bash
pytest
ruff check .
```

Start the FastAPI backend first. See the repository root README.
