"""NephroAI Plotly Dash evaluation and operational analytics.

This client talks to FastAPI over HTTP only. It never loads model weights,
opens the database, or fabricates evaluation metrics.
"""

from __future__ import annotations

from nephroai_dash.app_factory import create_dash_app
from nephroai_dash.config import get_settings

app = create_dash_app()
server = app.server


def main() -> None:
    settings = get_settings()
    app.run(host=settings.dash_host, port=settings.dash_port, debug=False)


if __name__ == "__main__":
    main()
