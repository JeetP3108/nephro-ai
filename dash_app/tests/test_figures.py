"""Plotly figures must stay empty when FastAPI has no stored results."""

from nephroai_dash.figures import (
    confidence_histogram,
    confusion_matrix_heatmap,
    metric_comparison_bar,
)


def test_empty_operational_charts_do_not_invent_points() -> None:
    figure = confidence_histogram([])
    assert figure.data == ()
    assert "No stored predictions" in figure.layout.annotations[0].text


def test_confusion_matrix_empty_state() -> None:
    figure = confusion_matrix_heatmap(
        [],
        None,
        has_matrix=False,
        message="No stored confusion matrix is available. Metrics are not fabricated.",
    )
    assert figure.data == ()
    assert "not fabricated" in figure.layout.annotations[0].text


def test_metric_chart_empty_state() -> None:
    figure = metric_comparison_bar([])
    assert figure.data == ()
    assert "never fabricated" in figure.layout.annotations[0].text


def test_confusion_matrix_renders_stored_values() -> None:
    figure = confusion_matrix_heatmap(
        ["Normal", "Tumor"],
        [[2, 0], [1, 1]],
        has_matrix=True,
        message="Stored confusion matrix from the latest evaluation run.",
    )
    assert figure.data
    assert [list(row) for row in figure.data[0].z] == [[2, 0], [1, 1]]
