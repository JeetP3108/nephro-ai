"""Dash layout contains the required analytics sections."""

from nephroai_dash.app_factory import create_dash_app
from nephroai_dash.layout import build_layout


def _collect_ids(component: object) -> set[str]:
    found: set[str] = set()
    component_id = getattr(component, "id", None)
    if isinstance(component_id, str):
        found.add(component_id)
    children = getattr(component, "children", None)
    if isinstance(children, list | tuple):
        for child in children:
            found.update(_collect_ids(child))
    elif children is not None:
        found.update(_collect_ids(children))
    return found


def test_layout_includes_required_sections() -> None:
    layout = build_layout()
    ids = _collect_ids(layout)
    for required in (
        "kpi-cards",
        "confidence-chart",
        "latency-chart",
        "review-chart",
        "predictions-table",
        "metrics-chart",
        "confusion-chart",
        "feedback-chart",
        "feedback-table",
        "filter-review-status",
        "filter-model-id",
    ):
        assert required in ids


def test_app_factory_registers_layout() -> None:
    app = create_dash_app()
    assert app.layout is not None
    assert app.callback_map
