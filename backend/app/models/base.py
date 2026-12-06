"""Shared SQLAlchemy declarative base.

All ORM models will inherit from `Base`. No application tables are defined
yet — this is only the foundation that Alembic and future model files will
build on.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Declarative base class for all ORM models (SQLAlchemy 2.x style)."""

    pass
