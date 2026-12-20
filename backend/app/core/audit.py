"""Audit-event helpers that never store image bytes, secrets, or PII."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.db.models import AuditEvent
from app.db.session import get_session_factory

logger = get_logger(__name__)

PREDICTION_CREATED = "prediction.created"
FEEDBACK_CREATED = "feedback.created"
EVALUATION_CREATED = "evaluation.created"
UPLOAD_REJECTED = "upload.rejected"
AUTH_REJECTED = "auth.rejected"


def add_audit_event(
    db: Session,
    *,
    event_type: str,
    resource_type: str,
    request_id: str,
    details: dict[str, Any],
    resource_id: str | None = None,
    actor: str | None = None,
) -> AuditEvent:
    event = AuditEvent(
        event_type=event_type,
        actor=actor,
        resource_type=resource_type,
        resource_id=resource_id,
        request_id=request_id,
        details=details,
    )
    db.add(event)
    return event


def record_audit_event(
    *,
    event_type: str,
    resource_type: str,
    request_id: str,
    details: dict[str, Any],
    resource_id: str | None = None,
    actor: str | None = None,
) -> None:
    """Persist an audit event on a short-lived session. Failures are logged, not raised."""

    session = get_session_factory()()
    try:
        add_audit_event(
            session,
            event_type=event_type,
            resource_type=resource_type,
            request_id=request_id,
            details=details,
            resource_id=resource_id,
            actor=actor,
        )
        session.commit()
    except Exception:
        session.rollback()
        logger.exception("audit_event_write_failed", extra={"event_type": event_type})
    finally:
        session.close()
