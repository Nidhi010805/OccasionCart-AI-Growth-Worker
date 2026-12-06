"""Central API router.

Aggregates all sub-routers into a single router that main.py mounts under
settings.api_v1_prefix. Only `health` has meaningful routes right now —
the rest are valid, empty routers so imports and Swagger docs work.
"""

from fastapi import APIRouter

from app.api import approvals, carts, checkout, health, merchant, payments, products, sessions
from app.api import dev
from app.api import analytics
from app.api import agent
from app.api import commerce
from app.api import growth

api_router = APIRouter()

api_router.include_router(health.router)
api_router.include_router(products.router)
api_router.include_router(sessions.router)
api_router.include_router(carts.router)
api_router.include_router(approvals.router)
api_router.include_router(checkout.router)
api_router.include_router(payments.router)
api_router.include_router(merchant.router)
api_router.include_router(dev.router)
api_router.include_router(analytics.router)
api_router.include_router(agent.router)
api_router.include_router(commerce.router)
api_router.include_router(growth.router)
