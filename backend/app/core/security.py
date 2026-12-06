"""Merchant authorization for the AI Growth Worker routes.

- GROWTH_API_KEY set      -> header X-Merchant-Key must match.
- GROWTH_API_KEY unset    -> allowed only when APP_ENV == "development".
- unset + not development -> 503 (fail closed).
"""

import hmac

from fastapi import Header, HTTPException, status

from app.core.config import get_settings


def require_merchant(x_merchant_key: str | None = Header(default=None)) -> str:
    """Return the merchant actor id for audit records, or raise."""
    settings = get_settings()

    if not settings.growth_api_key:
        if settings.app_env == "development":
            return "merchant:dev"
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "GROWTH_AUTH_NOT_CONFIGURED",
                "message": "GROWTH_API_KEY must be set outside development.",
            },
        )

    if not x_merchant_key or not hmac.compare_digest(
        x_merchant_key.encode(), settings.growth_api_key.encode()
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "MERCHANT_AUTH_FAILED", "message": "Invalid merchant key."},
        )
    return "merchant"