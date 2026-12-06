from __future__ import annotations

from uuid import UUID

from langchain.tools import tool
from sqlalchemy.orm import Session

from app.services.cart_service import (
    get_cart_by_session,
)
from app.services.product_service import (
    search_products,
)


def build_agent_tools(
    db: Session,
):
    @tool
    def get_cart_summary(
        session_id: str,
    ) -> dict:
        """Read the current cart for a shopping session."""

        cart = get_cart_by_session(
            db,
            UUID(session_id),
        )

        if cart is None:
            return {
                "exists": False,
            }

        return {
            "exists": True,
            "cart_id": str(cart.id),
            "cart_version": cart.version,
            "total_paise": cart.total_paise,
            "items": [
                {
                    "product_id": str(
                        item.product_id
                    ),
                    "quantity": item.quantity,
                    "unit_price_paise": (
                        item.unit_price_paise
                    ),
                }
                for item in cart.items
            ],
        }

    return [
        get_cart_summary,
    ]