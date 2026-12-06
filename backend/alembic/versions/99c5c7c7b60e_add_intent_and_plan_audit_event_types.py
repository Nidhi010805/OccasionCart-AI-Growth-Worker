"""add intent and plan audit event types

Revision ID: 99c5c7c7b60e
Revises: f4c7d2e1a9b0
Create Date: 2026-08-29 10:51:41.050203

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '99c5c7c7b60e'
down_revision: Union[str, Sequence[str], None] = 'f4c7d2e1a9b0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "ALTER TYPE audit_event_type "
        "ADD VALUE IF NOT EXISTS 'INTENT_PARSED'"
    )

    op.execute(
        "ALTER TYPE audit_event_type "
        "ADD VALUE IF NOT EXISTS 'PLAN_CREATED'"
    )

def downgrade() -> None:
    """Downgrade schema."""
    pass
