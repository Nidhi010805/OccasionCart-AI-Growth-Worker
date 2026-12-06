"""add agent quote authorized audit event

Revision ID: b7a42c9e4f11
Revises: 99c5c7c7b60e
Create Date: 2026-08-29
"""

from typing import (
    Sequence,
    Union,
)

from alembic import op


revision: str = (
    "b7a42c9e4f11"
)

down_revision: Union[
    str,
    None,
] = "99c5c7c7b60e"

branch_labels: Union[
    str,
    Sequence[str],
    None,
] = None

depends_on: Union[
    str,
    Sequence[str],
    None,
] = None


def upgrade() -> None:
    op.execute(
        "ALTER TYPE audit_event_type "
        "ADD VALUE IF NOT EXISTS "
        "'AGENT_QUOTE_AUTHORIZED'"
    )


def downgrade() -> None:
    # PostgreSQL enum values cannot be
    # removed safely in-place.
    # Keep the value.
    pass