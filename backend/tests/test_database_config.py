"""Tests for database URL handling in app.core.config.Settings.

These tests only exercise URL string transformation logic — they never
connect to a real database and never use production credentials.
"""

from app.core.config import Settings


def test_plain_postgresql_url_is_normalized_to_psycopg() -> None:
    settings = Settings(
        database_url="postgresql://user:secret@example.supabase.co:5432/postgres"
    )
    assert settings.database_url == (
        "postgresql+psycopg://user:secret@example.supabase.co:5432/postgres"
    )


def test_already_normalized_url_is_left_unchanged() -> None:
    url = "postgresql+psycopg://user:secret@example.supabase.co:5432/postgres"
    settings = Settings(database_url=url)
    assert settings.database_url == url


def test_missing_database_url_stays_none() -> None:
    settings = Settings(database_url=None)
    assert settings.database_url is None


def test_masked_database_url_hides_credentials() -> None:
    settings = Settings(
        database_url="postgresql://user:supersecret@example.supabase.co:5432/postgres"
    )
    masked = settings.masked_database_url
    assert masked is not None
    assert "supersecret" not in masked
    assert "user" not in masked
    assert "example.supabase.co" in masked
    assert masked.startswith("postgresql+psycopg://***@")


def test_masked_database_url_is_none_when_not_configured() -> None:
    settings = Settings(database_url=None)
    assert settings.masked_database_url is None