"""OccasionCart API — FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import get_settings
from app.core.logging import log_startup, logger

settings = get_settings()

def recover_growth_worker() -> dict | None:
    """Restart safety: SENDING tasks -> RETRYING (idempotent re-send), RUNNING
    runs finish drafting, due APPROVED/RETRYING tasks are sent.
    AWAITING_APPROVAL tasks are never touched: a human still has to decide."""
    from app.core.database import SessionLocal

    if not settings.growth_recover_on_startup or SessionLocal is None:
        return None
    from app.api.growth import runtime

    db = SessionLocal()
    try:
        summary = runtime.worker().recover_interrupted(db)
        logger.info("Growth worker startup recovery: %s", summary)
        return summary
    except Exception:  # never block the API from starting
        logger.exception("Growth worker startup recovery failed")
        return None
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    recover_growth_worker()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

log_startup()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/")
def read_root() -> dict[str, str]:
    """Root route with basic service info."""
    return {
        "service": "OccasionCart API",
        "status": "running",
        "docs": "/docs",
    }
