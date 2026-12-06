import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.look_planner import build_cross_sell_suggestions
from app.ai.schemas import ShoppingIntent
from app.models.audit_event import AuditEvent, AuditEventType
from app.models.product import Product, ProductCategory
from app.models.shopping_session import ShoppingSession


def _make_product(
    db: Session,
    *,
    category: ProductCategory,
    price_paise: int,
    stock_quantity: int = 10,
    is_active: bool = True,
) -> Product:
    product = Product(
        sku=f"XSELL-{uuid.uuid4().hex[:8].upper()}",
        name=f"{category.value.title()} cross-sell",
        category=category,
        description="Cross-sell test product.",
        price_paise=price_paise,
        currency="INR",
        primary_color="gold",
        secondary_colors=[],
        style_tags=["festive"],
        occasion_tags=["wedding"],
        material="test",
        stock_quantity=stock_quantity,
        image_url=None,
        is_active=is_active,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def test_cross_sell_is_bounded_and_does_not_mutate_cart(
    db_session: Session,
) -> None:
    primary = _make_product(
        db_session,
        category=ProductCategory.JEWELLERY,
        price_paise=550000,
    )
    footwear = _make_product(
        db_session,
        category=ProductCategory.FOOTWEAR,
        price_paise=129900,
    )
    _make_product(
        db_session,
        category=ProductCategory.CLUTCH,
        price_paise=200000,
    )
    _make_product(
        db_session,
        category=ProductCategory.ACCESSORY,
        price_paise=250000,
    )
    too_expensive = _make_product(
        db_session,
        category=ProductCategory.MAKEUP,
        price_paise=300000,
    )
    unavailable = _make_product(
        db_session,
        category=ProductCategory.OUTFIT,
        price_paise=100000,
        stock_quantity=0,
    )

    intent = ShoppingIntent(
        occasion="wedding",
        budget_paise=800000,
        style_preferences=["festive"],
    )

    suggestions = build_cross_sell_suggestions(
        db_session,
        intent=intent,
        selected_products=[primary],
        current_total_paise=550000,
    )

    suggestion_ids = {suggestion.product_id for suggestion in suggestions}

    assert len(suggestions) <= 3
    assert footwear.id in suggestion_ids
    assert too_expensive.id not in suggestion_ids
    assert unavailable.id not in suggestion_ids
    assert all(
        suggestion.price_paise <= 250000
        for suggestion in suggestions
    )
    assert all(suggestion.reason for suggestion in suggestions)


def test_cross_sell_add_uses_real_cart_mutation_and_invalidates_approval(
    client: TestClient,
    db_session: Session,
) -> None:
    session = ShoppingSession(
        budget_paise=800000,
        occasion="wedding",
    )
    db_session.add(session)
    db_session.commit()
    db_session.refresh(session)

    primary = _make_product(
        db_session,
        category=ProductCategory.JEWELLERY,
        price_paise=550000,
    )
    optional = _make_product(
        db_session,
        category=ProductCategory.FOOTWEAR,
        price_paise=129900,
    )

    cart_response = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    )
    cart_id = cart_response.json()["id"]

    primary_response = client.post(
        f"/api/v1/carts/{cart_id}/items",
        json={"product_id": str(primary.id)},
    )
    assert primary_response.status_code == 200

    approval_response = client.post(
        f"/api/v1/carts/{cart_id}/approve"
    )
    assert approval_response.status_code == 201
    approved_version = approval_response.json()["cart_version"]

    add_response = client.post(
        f"/api/v1/carts/{cart_id}/items",
        json={
            "product_id": str(optional.id),
            "source": "cross_sell",
        },
    )

    assert add_response.status_code == 200
    body = add_response.json()
    assert body["total_paise"] == 679900
    assert body["remaining_paise"] == 120100
    assert body["version"] == approved_version + 1

    latest_approval = client.get(
        f"/api/v1/carts/{cart_id}/approval"
    )
    assert latest_approval.json()["status"] == "INVALIDATED"

    accepted_event = db_session.query(AuditEvent).filter(
        AuditEvent.event_type == AuditEventType.CROSS_SELL_ACCEPTED,
        AuditEvent.session_id == session.id,
    ).one()
    assert accepted_event.metadata_json["added_value_paise"] == 129900


def test_cross_sell_add_rejects_over_budget_and_out_of_stock(
    client: TestClient,
    db_session: Session,
) -> None:
    session = ShoppingSession(
        budget_paise=600000,
        occasion="wedding",
    )
    db_session.add(session)
    db_session.commit()
    db_session.refresh(session)

    primary = _make_product(
        db_session,
        category=ProductCategory.JEWELLERY,
        price_paise=550000,
    )
    expensive = _make_product(
        db_session,
        category=ProductCategory.FOOTWEAR,
        price_paise=100000,
    )
    unavailable = _make_product(
        db_session,
        category=ProductCategory.CLUTCH,
        price_paise=10000,
        stock_quantity=0,
    )

    cart_id = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    ).json()["id"]
    assert client.post(
        f"/api/v1/carts/{cart_id}/items",
        json={"product_id": str(primary.id)},
    ).status_code == 200

    over_budget = client.post(
        f"/api/v1/carts/{cart_id}/items",
        json={"product_id": str(expensive.id), "source": "cross_sell"},
    )
    assert over_budget.status_code == 409

    out_of_stock = client.post(
        f"/api/v1/carts/{cart_id}/items",
        json={"product_id": str(unavailable.id), "source": "cross_sell"},
    )
    assert out_of_stock.status_code == 409
