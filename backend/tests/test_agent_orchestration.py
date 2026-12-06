import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.schemas import ShoppingIntent
from app.models.product import (
    Product,
    ProductCategory,
)


def test_full_agent_run(
    client: TestClient,
    db_session: Session,
    monkeypatch,
) -> None:
    product = Product(
        sku=f"FULL-{uuid.uuid4().hex[:8].upper()}",
        name="Full Agent Jewellery",
        category=ProductCategory.JEWELLERY,
        description="Full agent test.",
        price_paise=250000,
        currency="INR",
        primary_color="gold",
        secondary_colors=[],
        style_tags=["royal"],
        occasion_tags=["wedding"],
        material="test",
        stock_quantity=10,
        image_url=None,
        is_active=True,
    )

    db_session.add(product)
    db_session.commit()

    intent = ShoppingIntent(
        occasion="wedding",
        budget_paise=1000000,
        style_preferences=["royal"],
        priority_categories=[
            "JEWELLERY",
        ],
        requested_categories=[
            "JEWELLERY",
        ],
    )

    monkeypatch.setattr(
        "app.ai.graph.parse_shopping_intent",
        lambda prompt: intent,
    )

    response = client.post(
        "/api/v1/agent/run",
        json={
            "prompt": (
                "Wedding hai, 10k budget, "
                "premium jewellery chahiye."
            ),
            "create_cart": True,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["stage"] == "CART_READY"

    assert body["cart"] is not None

    # Cart starts empty; the catalog product is offered as a recommendation.
    assert body["cart"]["items"] == []
    assert str(product.id) in {
        item["product_id"]
        for item in body["plan"]["recommendations"]
    }

    assert (
        body["cart"]["within_budget"]
        is True
    )