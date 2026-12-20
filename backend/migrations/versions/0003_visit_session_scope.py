"""Scope hosted-demo predictions and feedback to anonymous visits.

Revision ID: 0003_visit_session_scope
Revises: 0002_evaluation_provenance
Create Date: 2026-12-20 15:50:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_visit_session_scope"
down_revision: str | None = "0002_evaluation_provenance"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("predictions") as batch_op:
        batch_op.add_column(sa.Column("session_id", sa.String(length=36), nullable=True))
        batch_op.create_index("ix_predictions_session_id", ["session_id"])
    with op.batch_alter_table("researcher_feedback") as batch_op:
        batch_op.add_column(sa.Column("session_id", sa.String(length=36), nullable=True))
        batch_op.create_index("ix_researcher_feedback_session_id", ["session_id"])
    with op.batch_alter_table("evaluation_runs") as batch_op:
        batch_op.add_column(sa.Column("session_id", sa.String(length=36), nullable=True))
        batch_op.create_index("ix_evaluation_runs_session_id", ["session_id"])


def downgrade() -> None:
    with op.batch_alter_table("evaluation_runs") as batch_op:
        batch_op.drop_index("ix_evaluation_runs_session_id")
        batch_op.drop_column("session_id")
    with op.batch_alter_table("researcher_feedback") as batch_op:
        batch_op.drop_index("ix_researcher_feedback_session_id")
        batch_op.drop_column("session_id")
    with op.batch_alter_table("predictions") as batch_op:
        batch_op.drop_index("ix_predictions_session_id")
        batch_op.drop_column("session_id")
