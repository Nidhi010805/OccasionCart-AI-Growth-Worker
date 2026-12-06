"""Shared pytest fixtures.

Tests run against a dedicated PostgreSQL test database.

The test database must be configured using TEST_DATABASE_URL.

Never use the main OccasionCart/Supabase database for pytest because
the test setup creates and drops tables during the test lifecycle.
"""

import os

# Tests drive recovery explicitly; never touch the real DB on app startup.
# Must be set before app.main is imported (settings are read at import).
os.environ["GROWTH_RECOVER_ON_STARTUP"] = "false"
from collections.abc import Generator

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.database import get_db
from app.main import app
from app.models.base import Base

# Load variables from the local .env file.
load_dotenv()

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")

if not TEST_DATABASE_URL:
    raise RuntimeError(
        "TEST_DATABASE_URL is not configured. "
        "Add a dedicated PostgreSQL test database URL to your .env file. "
        "Do not use the main OccasionCart database for pytest."
    )

test_engine = create_engine(
    TEST_DATABASE_URL,
    pool_pre_ping=True,
    # Supabase's transaction pooler cannot keep prepared statements.
    connect_args={"prepare_threshold": None},
)

TestSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine,
)


@pytest.fixture(scope="session", autouse=True)
def _setup_test_database() -> Generator[None, None, None]:
    """Create tables once before the test session and drop them afterwards."""
    Base.metadata.create_all(bind=test_engine)

    yield

    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Provide an isolated database transaction for each test."""
    connection = test_engine.connect()
    transaction = connection.begin()

    session = TestSessionLocal(bind=connection)

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture()
def client(
    db_session: Session,
) -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient using the dedicated test database."""

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)