"""Health check endpoints."""

from fastapi import APIRouter
from sqlalchemy import text

from app.core.config import get_settings
from app.schemas.common import DBHealthResponse, HealthResponse

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", response_model=HealthResponse)
def get_health() -> HealthResponse:
    """Basic liveness check — does not touch the database."""
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        environment=settings.app_env,
    )


@router.get("/db", response_model=DBHealthResponse)
def get_db_health() -> DBHealthResponse:
    """Database connectivity check.

    Reports 'not_configured' if DATABASE_URL is empty, 'ok' if a simple
    SELECT 1 succeeds, or 'error' if the connection fails. Never exposes
    credentials in the response.
    """
    settings = get_settings()

    if not settings.database_url:
        return DBHealthResponse(status="not_configured", database="postgresql")

    from app.core.database import engine

    try:
        if engine is None:
            return DBHealthResponse(status="not_configured", database="postgresql")

        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return DBHealthResponse(status="ok", database="postgresql")
    except Exception:
        return DBHealthResponse(status="error", database="postgresql")
