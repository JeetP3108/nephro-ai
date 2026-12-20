"""Scientific enterprise layout for the Dash analytics dashboard."""

from __future__ import annotations

from dash import dash_table, dcc, html

from nephroai_dash.config import PII_WARNING, RESEARCH_DISCLAIMER, get_api_base_url

PREDICTION_COLUMNS = [
    {"name": "Created", "id": "created_at"},
    {"name": "Label", "id": "predicted_label"},
    {"name": "Confidence", "id": "confidence"},
    {"name": "Threshold", "id": "threshold"},
    {"name": "Review", "id": "review_status"},
    {"name": "Latency (ms)", "id": "latency_ms"},
    {"name": "Mode", "id": "mode"},
    {"name": "Format", "id": "image_format"},
    {"name": "Prediction ID", "id": "id"},
]

FEEDBACK_COLUMNS = [
    {"name": "Created", "id": "created_at"},
    {"name": "Category", "id": "category"},
    {"name": "Comment", "id": "comment"},
    {"name": "Prediction ID", "id": "prediction_id"},
]

MODEL_COLUMNS = [
    {"name": "Name", "id": "name"},
    {"name": "Version", "id": "version"},
    {"name": "Mode", "id": "mode"},
    {"name": "Adapter", "id": "adapter_type"},
    {"name": "Research only", "id": "research_only"},
    {"name": "Active", "id": "active"},
    {"name": "Classes", "id": "classes"},
]


def _table(table_id: str, columns: list[dict[str, str]]) -> dash_table.DataTable:
    return dash_table.DataTable(
        id=table_id,
        columns=columns,
        data=[],
        page_size=10,
        style_table={"overflowX": "auto"},
        style_header={
            "backgroundColor": "#18354A",
            "color": "#F8FAFC",
            "fontWeight": "600",
            "border": "1px solid #D5DEE6",
        },
        style_cell={
            "backgroundColor": "#FFFFFF",
            "color": "#18354A",
            "border": "1px solid #D5DEE6",
            "fontFamily": "Inter, sans-serif",
            "fontSize": "13px",
            "padding": "8px",
            "textAlign": "left",
        },
        style_data_conditional=[
            {"if": {"row_index": "odd"}, "backgroundColor": "#F5F7FA"},
        ],
    )


def build_layout() -> html.Div:
    return html.Div(
        className="nephro-shell",
        children=[
            dcc.Interval(id="refresh-interval", interval=15_000, n_intervals=0),
            html.Div(
                className="nephro-header",
                children=[
                    html.H1("NephroAI Evaluation & Operational Analytics"),
                    html.P(
                        "Research-only Plotly Dash client. FastAPI is the single source of truth."
                    ),
                ],
            ),
            html.Div(id="status-badges", className="badge-row"),
            html.Div(RESEARCH_DISCLAIMER, className="disclaimer"),
            html.Div(id="demo-banner"),
            html.Div(id="api-error"),
            html.P(
                f"API base URL: {get_api_base_url()}",
                className="muted",
            ),
            dcc.Tabs(
                id="dashboard-tabs",
                value="operational",
                children=[
                    dcc.Tab(
                        label="Operational & Latency Analytics",
                        value="operational",
                        children=[
                            html.H2("Operational & Latency Analytics", className="section-title"),
                            html.P(
                                "KPI cards and charts use stored prediction measurements only.",
                                className="muted",
                            ),
                            html.Div(id="kpi-cards", className="kpi-grid"),
                            html.Div(
                                className="chart-grid",
                                children=[
                                    dcc.Graph(id="confidence-chart"),
                                    dcc.Graph(id="latency-chart"),
                                    dcc.Graph(id="review-chart"),
                                ],
                            ),
                            html.Div(
                                className="filters",
                                children=[
                                    dcc.Dropdown(
                                        id="filter-review-status",
                                        options=[
                                            {"label": "All review statuses", "value": ""},
                                            {
                                                "label": "Above threshold",
                                                "value": "above_threshold",
                                            },
                                            {
                                                "label": "Requires research review",
                                                "value": "requires_research_review",
                                            },
                                        ],
                                        value="",
                                        clearable=False,
                                        style={"minWidth": "240px"},
                                    ),
                                    dcc.Dropdown(
                                        id="filter-model-id",
                                        options=[{"label": "All models", "value": ""}],
                                        value="",
                                        clearable=False,
                                        style={"minWidth": "280px"},
                                    ),
                                ],
                            ),
                            html.Div(id="predictions-empty", className="empty-state"),
                            _table("predictions-table", PREDICTION_COLUMNS),
                        ],
                    ),
                    dcc.Tab(
                        label="Evaluation & Model Comparison",
                        value="evaluation",
                        children=[
                            html.H2("Evaluation & Model Comparison", className="section-title"),
                            html.P(
                                "Charts render stored held-out evaluation runs only.",
                                className="muted",
                            ),
                            html.Div(id="evaluation-empty"),
                            html.Div(
                                id="model-table-wrap",
                                children=[_table("models-table", MODEL_COLUMNS)],
                            ),
                            html.Div(
                                className="chart-grid",
                                children=[
                                    dcc.Graph(id="metrics-chart"),
                                    dcc.Graph(id="confusion-chart"),
                                ],
                            ),
                        ],
                    ),
                    dcc.Tab(
                        label="Researcher Feedback Signals",
                        value="feedback",
                        children=[
                            html.H2("Researcher Feedback Signals", className="section-title"),
                            html.P(PII_WARNING, className="muted"),
                            html.Div(id="feedback-empty", className="empty-state"),
                            dcc.Graph(id="feedback-chart"),
                            _table("feedback-table", FEEDBACK_COLUMNS),
                        ],
                    ),
                ],
            ),
        ],
    )
