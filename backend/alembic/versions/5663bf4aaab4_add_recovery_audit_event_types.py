"""add recovery audit event types

Revision ID: 5663bf4aaab4
Revises: 8f4655e8b2c7
Create Date: 2026-08-23 21:43:35.767531

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5663bf4aaab4'
down_revision: Union[str, Sequence[str], None] = '8f4655e8b2c7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
