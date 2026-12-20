"""Dash callbacks that render FastAPI snapshots."""

from __future__ import annotations

from dash import Dash, Input, Output, html

from nephroai_dash.api_client import NephroAIClient
from nephroai_dash.data import DashboardSnapshot, load_snapshot
from nephroai_dash.figures import (
    confidence_histogram,
    confusion_matrix_heatmap,
    feedback_breakdown_bar,
    latency_histogram,
    metric_comparison_bar,
    review_flag_bar,
)
from nephroai_dash.transforms import (
    confidence_values,
    evaluation_empty_state,
    feedback_breakdown,
    feedback_table_rows,
    kpi_cards,
    latency_values,
    model_table_rows,
    numeric_metric_rows,
    prediction_table_rows,
    review_flag_counts,
)


def register_callbacks(app: Dash) -> None:
    @app.callback(
        Output("status-badges", "children"),
        Output("demo-banner", "children"),
        Output("api-error", "children"),
        Output("kpi-cards", "children"),
        Output("confidence-chart", "figure"),
        Output("latency-chart", "figure"),
        Output("review-chart", "figure"),
        Output("predictions-table", "data"),
        Output("predictions-empty", "children"),
        Output("predictions-empty", "style"),
        Output("evaluation-empty", "children"),
        Output("models-table", "data"),
        Output("metrics-chart", "figure"),
        Output("confusion-chart", "figure"),
        Output("feedback-chart", "figure"),
        Output("feedback-table", "data"),
        Output("feedback-empty", "children"),
        Output("feedback-empty", "style"),
        Input("refresh-interval", "n_intervals"),
        Input("filter-review-status", "value"),
        Input("filter-model-id", "value"),
    )
    def refresh_dashboard(
        _n_intervals: int,
        review_status: str | None,
        model_id: str | None,
    ) -> tuple[object, ...]:
        with NephroAIClient() as client:
            snapshot = load_snapshot(
                client,
                review_status=review_status or None,
                model_id=model_id or None,
            )
        rendered = render_snapshot(snapshot)
        # Drop model dropdown options from the filter-driven refresh to avoid a loop.
        return rendered[:10] + rendered[11:]

    @app.callback(
        Output("filter-model-id", "options"),
        Input("refresh-interval", "n_intervals"),
    )
    def refresh_model_options(_n_intervals: int) -> list[dict[str, str]]:
        with NephroAIClient() as client:
            snapshot = load_snapshot(client)
        return model_filter_options(snapshot)


def model_filter_options(snapshot: DashboardSnapshot) -> list[dict[str, str]]:
    return [{"label": "All models", "value": ""}] + [
        {
            "label": f"{model.name} {model.version} · {model.mode}",
            "value": str(model.id),
        }
        for model in snapshot.models
    ]


def render_snapshot(snapshot: DashboardSnapshot) -> tuple[object, ...]:
    badges = _badges(snapshot)
    demo_banner = _demo_banner(snapshot)
    error = (
        html.Div(snapshot.error, className="error-state")
        if snapshot.error
        else html.Div()
    )
    kpis = [
        html.Div(
            className="kpi-card",
            children=[
                html.Div(card["label"], className="label"),
                html.Div(card["value"], className="value"),
            ],
        )
        for card in kpi_cards(
            snapshot.stats,
            ready_status=snapshot.ready.status if snapshot.ready else None,
            adapter_mode=snapshot.ready.adapter_mode if snapshot.ready else None,
        )
    ]
    prediction_rows = prediction_table_rows(snapshot.predictions)
    predictions_empty = (
        "No stored predictions match the current filters."
        if not prediction_rows
        else ""
    )
    predictions_empty_style = {} if not prediction_rows else {"display": "none"}
    model_options = model_filter_options(snapshot)
    empty_eval = evaluation_empty_state(snapshot.evaluation)
    evaluation_empty = (
        html.Div(
            [
                html.Strong(empty_eval["title"]),
                html.P(empty_eval["message"]),
            ],
            className="empty-state",
        )
        if empty_eval
        else html.Div()
    )
    metric_rows = (
        numeric_metric_rows(snapshot.evaluation, snapshot.models)
        if snapshot.evaluation
        else []
    )
    confusion = snapshot.confusion
    confusion_figure = confusion_matrix_heatmap(
        confusion.labels if confusion else [],
        confusion.confusion_matrix if confusion else None,
        has_matrix=bool(confusion and confusion.has_matrix),
        message=(
            confusion.message
            if confusion
            else "No stored confusion matrix is available. Metrics are not fabricated."
        ),
    )
    feedback_rows = feedback_table_rows(snapshot.feedback)
    feedback_empty = (
        "No researcher feedback notes are stored yet."
        if not feedback_rows
        else ""
    )
    feedback_empty_style = {} if not feedback_rows else {"display": "none"}
    return (
        badges,
        demo_banner,
        error,
        kpis,
        confidence_histogram(confidence_values(snapshot.predictions)),
        latency_histogram(latency_values(snapshot.predictions)),
        review_flag_bar(review_flag_counts(snapshot.stats)),
        prediction_rows,
        predictions_empty,
        predictions_empty_style,
        model_options,
        evaluation_empty,
        model_table_rows(snapshot.models),
        metric_comparison_bar(metric_rows),
        confusion_figure,
        feedback_breakdown_bar(feedback_breakdown(snapshot.feedback)),
        feedback_rows,
        feedback_empty,
        feedback_empty_style,
    )


def _badges(snapshot: DashboardSnapshot) -> list[html.Span]:
    badges: list[html.Span] = []
    if snapshot.error:
        badges.append(html.Span("API unreachable", className="badge badge-down"))
    elif snapshot.ready and snapshot.ready.status == "ready":
        badges.append(html.Span("API ready", className="badge badge-ready"))
    else:
        badges.append(html.Span("API not ready", className="badge badge-down"))
    if snapshot.ready and snapshot.ready.adapter_mode == "demo":
        badges.append(html.Span("Demo Mode", className="badge badge-demo"))
    badges.append(html.Span("Research only", className="badge"))
    return badges


def _demo_banner(snapshot: DashboardSnapshot) -> html.Div:
    if snapshot.ready and snapshot.ready.adapter_mode == "demo":
        return html.Div(
            "Demo Mode is active. Outputs are labeled mode: demo and must not be "
            "treated as trained-model accuracy or clinical findings.",
            className="disclaimer",
        )
    return html.Div()
