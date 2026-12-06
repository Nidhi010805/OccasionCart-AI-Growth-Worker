import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.schemas import RefinementIntent
from app.models.product import (
    Product,
    ProductCategory,
)
from app.models.shopping_session import (
    ShoppingSession,
)


def _product(
    db: Session,
    *,
    price_paise: int,
) -> Product:
    product = Product(
        sku=f"RF-{uuid.uuid4().hex[:8].upper()}",
        name="Refinement Jewellery",
        category=ProductCategory.JEWELLERY,
        description="Refinement test.",
        price_paise=price_paise,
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

    db.add(product)
    db.commit()
    db.refresh(product)

    return product


def test_agent_upgrades_category(
    client: TestClient,
    db_session: Session,
    monkeypatch,
) -> None:
    session = ShoppingSession(
        budget_paise=1000000,
        occasion="wedding",
    )

    db_session.add(session)
    db_session.commit()
    db_session.refresh(session)

    cheap = _product(
        db_session,
        price_paise=100000,
    )

    premium = _product(
        db_session,
        price_paise=300000,
    )

    cart = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    ).json()

    client.post(
        f"/api/v1/carts/{cart['id']}/items",
        json={
            "product_id": str(cheap.id),
            "quantity": 1,
        },
    )

    monkeypatch.setattr(
        "app.ai.refinement_service.parse_refinement_intent",
        lambda message: RefinementIntent(
            action="UPGRADE_CATEGORY",
            category="JEWELLERY",
            desired_styles=["royal"],
        ),
    )

    response = client.post(
        "/api/v1/agent/refine-cart",
        json={
            "session_id": str(session.id),
            "message": (
                "Jewellery aur premium karo"
            ),
        },
    )

    assert response.status_code == 200

    body = response.json()

    ids = {
        item["product_id"]
        for item in body["cart"]["items"]
    }

    assert str(premium.id) in ids
    assert str(cheap.id) not in ids

    assert body["approval_required"] is True