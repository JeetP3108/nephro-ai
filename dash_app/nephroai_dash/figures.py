"""Plotly figures built only from FastAPI payloads. Empty inputs stay empty."""

from __future__ import annotations

from typing import Any

import plotly.graph_objects as go

NAVY = "#18354A"
STEEL = "#426C94"
CANVAS = "#F5F7FA"
CARD = "#FFFFFF"
MUTED = "#4B6274"


def empty_figure(title: str, message: str) -> go.Figure:
    figure = go.Figure()
    figure.update_layout(
        title=title,
        paper_bgcolor=CARD,
        plot_bgcolor=CARD,
        font=dict(color=NAVY, family="Inter, sans-serif"),
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        annotations=[
            dict(
                text=message,
                x=0.5,
                y=0.5,
                xref="paper",
                yref="paper",
                showarrow=False,
                font=dict(color=MUTED, size=13),
            )
        ],
        margin=dict(l=30, r=20, t=50, b=30),
        height=320,
    )
    return figure


def _base_layout(title: str) -> dict[str, Any]:
    return dict(
        title=title,
        paper_bgcolor=CARD,
        plot_bgcolor=CARD,
        font=dict(color=NAVY, family="Inter, sans-serif"),
        margin=dict(l=40, r=20, t=50, b=40),
        height=320,
    )


def confidence_histogram(values: list[float]) -> go.Figure:
    if not values:
        return empty_figure(
            "Confidence distribution",
            "No stored predictions are available for a confidence chart.",
        )
    figure = go.Figure(data=[go.Histogram(x=values, marker_color=STEEL, nbinsx=10)])
    figure.update_layout(**_base_layout("Confidence distribution"))
    figure.update_xaxes(title="Confidence", range=[0, 1])
    figure.update_yaxes(title="Predictions")
    return figure


def latency_histogram(values: list[float]) -> go.Figure:
    if not values:
        return empty_figure(
            "Latency distribution",
            "No stored predictions are available for a latency chart.",
        )
    figure = go.Figure(data=[go.Histogram(x=values, marker_color=NAVY, nbinsx=10)])
    figure.update_layout(**_base_layout("Latency distribution"))
    figure.update_xaxes(title="Latency (ms)")
    figure.update_yaxes(title="Predictions")
    return figure


def review_flag_bar(counts: dict[str, int]) -> go.Figure:
    if not counts:
        return empty_figure(
            "Review-flag breakdown",
            "No stored predictions are available for review-status counts.",
        )
    figure = go.Figure(
        data=[
            go.Bar(
                x=list(counts.keys()),
                y=list(counts.values()),
                marker_color=STEEL,
            )
        ]
    )
    figure.update_layout(**_base_layout("Review-flag breakdown"))
    figure.update_yaxes(title="Predictions")
    return figure


def confusion_matrix_heatmap(
    labels: list[str],
    matrix: list[list[int]] | None,
    *,
    has_matrix: bool,
    message: str,
) -> go.Figure:
    if not has_matrix or not matrix:
        return empty_figure("Confusion matrix", message)
    figure = go.Figure(
        data=go.Heatmap(
            z=matrix,
            x=labels,
            y=labels,
            colorscale=[[0, CANVAS], [1, STEEL]],
            text=matrix,
            texttemplate="%{text}",
            hoverongaps=False,
        )
    )
    figure.update_layout(**_base_layout("Stored confusion matrix"))
    figure.update_xaxes(title="Predicted")
    figure.update_yaxes(title="Actual", autorange="reversed")
    return figure


def metric_comparison_bar(rows: list[dict[str, Any]]) -> go.Figure:
    if not rows:
        return empty_figure(
            "Metric comparison",
            "No verified held-out evaluation runs recorded yet — metrics are never fabricated",
        )
    figure = go.Figure(
        data=[
            go.Bar(
                x=[f"{row['run']} · {row['metric']}" for row in rows],
                y=[row["value"] for row in rows],
                marker_color=STEEL,
                text=[row["model"] for row in rows],
            )
        ]
    )
    figure.update_layout(**_base_layout("Stored evaluation metrics"))
    figure.update_yaxes(title="Metric value")
    return figure


def feedback_breakdown_bar(counts: dict[str, int]) -> go.Figure:
    if not counts:
        return empty_figure(
            "Researcher feedback signals",
            "No researcher feedback notes are stored yet.",
        )
    figure = go.Figure(
        data=[
            go.Bar(
                x=list(counts.keys()),
                y=list(counts.values()),
                marker_color=NAVY,
            )
        ]
    )
    figure.update_layout(**_base_layout("Agreement and disagreement signals"))
    figure.update_yaxes(title="Notes")
    return figure
