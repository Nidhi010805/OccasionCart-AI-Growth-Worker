import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.look_planner import build_recommendation_reason
from app.ai.schemas import ShoppingIntent
from app.models.product import (
    Product,
    ProductCategory,
)


def _make_product(
    db: Session,
    *,
    category: ProductCategory,
    price_paise: int,
    style_tags: list[str],
) -> Product:
    product = Product(
        sku=f"AI-{uuid.uuid4().hex[:8].upper()}",
        name="AI Test Product",
        category=category,
        description="AI planner test product.",
        price_paise=price_paise,
        currency="INR",
        primary_color="gold",
        secondary_colors=[],
        style_tags=style_tags,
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


def test_plan_uses_real_catalog_products(
    client: TestClient,
    db_session: Session,
    monkeypatch,
) -> None:
    jewellery = _make_product(
        db_session,
        category=ProductCategory.JEWELLERY,
        price_paise=300000,
        style_tags=["royal"],
    )

    footwear = _make_product(
        db_session,
        category=ProductCategory.FOOTWEAR,
        price_paise=100000,
        style_tags=["elegant"],
    )

    clutch = _make_product(
        db_session,
        category=ProductCategory.CLUTCH,
        price_paise=80000,
        style_tags=["royal"],
    )

    fake_intent = ShoppingIntent(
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
        lambda prompt: fake_intent,
    )

    response = client.post(
        "/api/v1/agent/plan-look",
        json={
            "prompt": (
                "Wedding look under 10k."
            )
        },
    )

    assert response.status_code == 200

    body = response.json()

    # Recommendation is not consent: the planner returns candidate
    # products in `recommendations` and never auto-selects them.
    assert body["plan"]["products"] == []
    assert body["plan"]["total_paise"] == 0

    product_ids = {
        item["product_id"]
        for item in body["plan"]["recommendations"]
    }

    assert str(jewellery.id) in product_ids
    assert str(footwear.id) in product_ids
    assert str(clutch.id) in product_ids

    assert (
        body["plan"]["total_paise"]
        <= 1000000
    )

    assert (
        body["plan"]["within_budget"]
        is True
    )

    assert all(
        item["reason"].strip()
        for item in body["plan"]["recommendations"]
    )


def test_recommendation_reason_reflects_priority_and_allocation(
    db_session: Session,
) -> None:
    product = _make_product(
        db_session,
        category=ProductCategory.JEWELLERY,
        price_paise=325000,
        style_tags=["royal"],
    )

    intent = ShoppingIntent(
        occasion="wedding",
        budget_paise=1000000,
        priority_categories=["JEWELLERY"],
    )

    reason = build_recommendation_reason(
        product=product,
        category="JEWELLERY",
        intent=intent,
        category_budget_paise=350000,
    )

    assert "priority for jewellery" in reason.lower()
    assert "₹3,500" in reason
    assert "ai selected" not in reason.lower()


def test_low_priority_reason_uses_occasion_and_allocation(
    db_session: Session,
) -> None:
    product = _make_product(
        db_session,
        category=ProductCategory.FOOTWEAR,
        price_paise=149900,
        style_tags=[],
    )

    intent = ShoppingIntent(
        occasion="wedding",
        budget_paise=1000000,
        low_priority_categories=["FOOTWEAR"],
    )

    reason = build_recommendation_reason(
        product=product,
        category="FOOTWEAR",
        intent=intent,
        category_budget_paise=200000,
    )

    # Low-priority categories fall through to the occasion-based reason,
    # which only quotes real allocation facts.
    assert "wedding" in reason.lower()
    assert "₹2,000" in reason


def test_recommendation_reason_handles_missing_optional_intent_fields(
    db_session: Session,
) -> None:
    product = _make_product(
        db_session,
        category=ProductCategory.CLUTCH,
        price_paise=80000,
        style_tags=[],
    )

    reason = build_recommendation_reason(
        product=product,
        category="CLUTCH",
        intent=ShoppingIntent(),
        category_budget_paise=150000,
    )

    assert reason
    assert "clutch" in reason.lower()



def test_planner_requires_budget(
    client: TestClient,
    monkeypatch,
) -> None:
    fake_intent = ShoppingIntent(
        occasion="wedding",
        requested_categories=[
            "JEWELLERY",
        ],
    )

    monkeypatch.setattr(
        "app.ai.graph.parse_shopping_intent",
        lambda prompt: fake_intent,
    )

    response = client.post(
        "/api/v1/agent/plan-look",
        json={
            "prompt": "Wedding look please."
        },
    )

    # The graph stops at BUDGET_REQUIRED and the route reports it as 409.
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "BUDGET_REQUIRED"