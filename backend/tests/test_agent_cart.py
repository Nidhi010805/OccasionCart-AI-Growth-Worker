import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.schemas import ShoppingIntent
from app.models.product import (
    Product,
    ProductCategory,
)


def _product(
    db: Session,
    *,
    category: ProductCategory,
    price_paise: int,
) -> Product:
    product = Product(
        sku=f"AC-{uuid.uuid4().hex[:8].upper()}",
        name=f"Agent {category.value}",
        category=category,
        description="Agent cart test.",
        price_paise=price_paise,
        currency="INR",
        primary_color="gold",
        secondary_colors=[],
        style_tags=[
            "royal",
            "elegant",
        ],
        occasion_tags=[
            "wedding",
        ],
        material="test",
        stock_quantity=10,
        image_url=None,
        is_active=True,
    )

    db.add(product)
    db.commit()
    db.refresh(product)

    return product


def test_agent_builds_real_cart(
    client: TestClient,
    db_session: Session,
    monkeypatch,
) -> None:
    jewellery = _product(
        db_session,
        category=ProductCategory.JEWELLERY,
        price_paise=300000,
    )

    footwear = _product(
        db_session,
        category=ProductCategory.FOOTWEAR,
        price_paise=100000,
    )

    clutch = _product(
        db_session,
        category=ProductCategory.CLUTCH,
        price_paise=80000,
    )

    intent = ShoppingIntent(
        occasion="wedding",
        event_time="night",
        budget_paise=1000000,
        style_preferences=[
            "royal",
            "elegant",
        ],
        priority_categories=[
            "JEWELLERY",
        ],
        low_priority_categories=[
            "FOOTWEAR",
            "CLUTCH",
        ],
        requested_categories=[
            "JEWELLERY",
            "FOOTWEAR",
            "CLUTCH",
        ],
    )

    monkeypatch.setattr(
        "app.ai.graph.parse_shopping_intent",
        lambda prompt: intent,
    )

    response = client.post(
        "/api/v1/agent/build-cart",
        json={
            "prompt": (
                "Wedding look under 10k."
            )
        },
    )

    assert response.status_code == 200

    body = response.json()

    # The agent creates a real but EMPTY cart: recommendations are offered,
    # and only the shopper adds items (recommendation is not consent).
    assert body["cart"]["items"] == []
    assert body["cart"]["total_paise"] == 0

    ids = {
        item["product_id"]
        for item in body["plan"]["recommendations"]
    }

    assert str(jewellery.id) in ids
    assert str(footwear.id) in ids
    assert str(clutch.id) in ids

    assert body["cart"]["within_budget"] is True

    assert (
        body["cart"]["total_paise"]
        <= 1000000
    )