"""Read-only synthetic showcase records for the hosted research demo."""

from __future__ import annotations

from sqlalchemy import ColumnElement, or_
from sqlalchemy.orm import InstrumentedAttribute

SHOWCASE_SESSION_ID = "showcase"
SHOWCASE_DISCLAIMER = (
    "Synthetic showcase run for the research demo. "
    "This is not a patient study, not a trained-model score, and not a diagnosis."
)


def is_showcase_session(session_id: str | None) -> bool:
    return session_id == SHOWCASE_SESSION_ID


def visible_to_visit(
    column: InstrumentedAttribute[str | None] | ColumnElement[str | None],
    session_id: str | None,
) -> ColumnElement[bool] | None:
    """When visit isolation is on, show the caller's rows plus showcase rows."""

    if session_id is None:
        return None
    return or_(column == session_id, column == SHOWCASE_SESSION_ID)


def record_visible(record_session_id: str | None, session_id: str | None) -> bool:
    if session_id is None:
        return True
    return record_session_id in {session_id, SHOWCASE_SESSION_ID}
