"""Basic application logging configuration.

Keeps things simple: standard library logging only. No secrets, passwords,
or credentials should ever be passed into a log call.
"""

import logging
import sys

from app.core.config import get_settings


def configure_logging() -> logging.Logger:
    """Configure root logging for the application and return the app logger."""
    settings = get_settings()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        stream=sys.stdout,
    )

    logger = logging.getLogger(settings.app_name)
    return logger


logger = configure_logging()


def log_startup() -> None:
    """Log a clean startup message (no secrets)."""
    settings = get_settings()
    logger.info(
        "Starting %s | environment=%s | db_configured=%s",
        settings.app_name,
        settings.app_env,
        bool(settings.database_url),
    )


def log_error(message: str, exc: Exception | None = None) -> None:
    """Log an error without leaking sensitive details."""
    if exc is not None:
        logger.error("%s | %s", message, type(exc).__name__)
    else:
        logger.error(message)
