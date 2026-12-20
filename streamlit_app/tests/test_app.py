"""Streamlit app smoke tests for error and empty states."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def test_app_renders_when_api_is_unreachable(monkeypatch) -> None:
    monkeypatch.setenv("NEPHROAI_API_BASE_URL", "http://127.0.0.1:1")
    app = AppTest.from_file(str(APP_PATH), default_timeout=15)
    app.run()
    assert not app.exception
    markdown = " ".join(block.value for block in app.markdown)
    assert "Experimentation Playground" in markdown or any(
        "Playground" in str(title.value) for title in app.title
    )
    errors = " ".join(error.value for error in app.error)
    assert "Unable to reach the NephroAI API" in errors or "Start FastAPI" in errors
