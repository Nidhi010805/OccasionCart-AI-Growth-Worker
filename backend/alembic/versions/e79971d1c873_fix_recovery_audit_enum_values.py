"""fix recovery audit enum values

Revision ID: e79971d1c873
Revises: 5663bf4aaab4
Create Date: 2026-08-23 22:02:23.264799

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e79971d1c873'
down_revision: Union[str, Sequence[str], None] = '5663bf4aaab4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "ALTER TYPE audit_event_type "
        "ADD VALUE IF NOT EXISTS 'RECOVERY_REQUIRED'"
    )

    op.execute(
        "ALTER TYPE audit_event_type "
        "ADD VALUE IF NOT EXISTS "
        "'RECOVERY_CANDIDATES_GENERATED'"
    )

    op.execute(
        "ALTER TYPE audit_event_type "
        "ADD VALUE IF NOT EXISTS "
        "'RECOVERY_REPLACEMENT_APPLIED'"
    )

def downgrade() -> None:
    """Downgrade schema."""
    pass
