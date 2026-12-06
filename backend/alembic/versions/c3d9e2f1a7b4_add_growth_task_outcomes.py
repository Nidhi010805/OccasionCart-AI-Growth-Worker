"""add measured outcome columns to worker_tasks

Revision ID: c3d9e2f1a7b4
Revises: be7f96c7a59b
Create Date: 2026-12-05 22:30:00

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "c3d9e2f1a7b4"
down_revision: Union[str, Sequence[str], None] = "be7f96c7a59b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("worker_tasks", sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("worker_tasks", sa.Column("outcome", sa.String(length=24), nullable=True))
    op.add_column(
        "worker_tasks", sa.Column("outcome_value_paise", sa.Integer(), nullable=True)
    )
    op.add_column(
        "worker_tasks", sa.Column("outcome_order_ref", sa.String(length=40), nullable=True)
    )
    op.add_column(
        "worker_tasks", sa.Column("outcome_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_index("ix_worker_tasks_outcome", "worker_tasks", ["outcome"])


def downgrade() -> None:
    op.drop_index("ix_worker_tasks_outcome", table_name="worker_tasks")
    for col in ("outcome_at", "outcome_order_ref", "outcome_value_paise", "outcome", "sent_at"):
        op.drop_column("worker_tasks", col)
