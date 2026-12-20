"""Dash application factory."""

from __future__ import annotations

from dash import Dash

from nephroai_dash.callbacks import register_callbacks
from nephroai_dash.layout import build_layout


def create_dash_app() -> Dash:
    app = Dash(
        __name__,
        title="NephroAI Analytics",
        suppress_callback_exceptions=True,
        assets_folder=str(_assets_folder()),
    )
    app.layout = build_layout()
    register_callbacks(app)
    return app


def _assets_folder() -> str:
    from pathlib import Path

    return str(Path(__file__).resolve().parents[1] / "assets")
