# NephroAI Streamlit playground

Research-only experimentation client. This app calls FastAPI over HTTP. It does not load models, write the database, or retain uploaded images.

```bash
cd streamlit_app
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
export NEPHROAI_API_BASE_URL=http://localhost:8000
streamlit run app.py
```

```bash
pytest
ruff check .
```

Start the FastAPI backend first. See the repository root README.
