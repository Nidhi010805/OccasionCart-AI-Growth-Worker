"""add cross-sell audit event types

Revision ID: f4c7d2e1a9b0
Revises: e79971d1c873
Create Date: 2026-08-28

"""
from typing import Sequence, Union

from alembic import op


revision: str = "f4c7d2e1a9b0"
down_revision: Union[str, Sequence[str], None] = "e79971d1c873"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "ALTER TYPE audit_event_type "
        "ADD VALUE IF NOT EXISTS 'CROSS_SELL_OFFERED'"
    )
    op.execute(
        "ALTER TYPE audit_event_type "
        "ADD VALUE IF NOT EXISTS 'CROSS_SELL_ACCEPTED'"
    )


def downgrade() -> None:
    pass
