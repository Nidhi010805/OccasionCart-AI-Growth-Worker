"""Database engine and session configuration.

Uses SQLAlchemy 2.x (synchronous — the project does not use async
SQLAlchemy). The application must still be able to start (and serve the
health endpoint) even when DATABASE_URL is not configured yet. We never
silently fall back to SQLite — PostgreSQL is the only supported backend.

DATABASE_URL is expected in the form:

    postgresql+psycopg://USERNAME:PASSWORD@HOST:PORT/DATABASE

A plain `postgresql://` URL (as Supabase provides) is automatically
normalized to use the psycopg driver in app.core.config.Settings.
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.logging import logger

settings = get_settings()

engine: Engine | None = None
SessionLocal: sessionmaker[Session] | None = None

if settings.database_url:
    # pool_pre_ping avoids handing out stale/dropped connections (common
    # with hosted Postgres providers that recycle idle connections).
    # connect_timeout keeps startup/requests from hanging indefinitely if
    # the database is unreachable.
    engine = create_engine(
        settings.database_url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
                connect_args={
            "connect_timeout": 10,
            "prepare_threshold": None,  # needed for Supabase pooler (port 6543)
        },
    )
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    logger.info("Database engine configured for %s", settings.masked_database_url)
else:
    logger.info("DATABASE_URL not set — database-backed routes are disabled.")


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a database session.

    Raises a RuntimeError if DATABASE_URL has not been configured. Routes
    that depend on the database should handle this gracefully until the
    database is wired up.
    """
    if SessionLocal is None:
        raise RuntimeError(
            "DATABASE_URL is not configured. Set it in your .env file to use "
            "database-backed routes."
        )

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()