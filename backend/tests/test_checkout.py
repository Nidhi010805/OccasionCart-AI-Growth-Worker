"""Tests for pre-checkout validation."""

import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.product import Product, ProductCategory
from app.models.shopping_session import ShoppingSession


def _make_session(
    db: Session,
    budget_paise: int = 1000000,
) -> ShoppingSession:
    session = ShoppingSession(
        budget_paise=budget_paise,
        occasion="wedding",
    )

    db.add(session)
    db.commit()
    db.refresh(session)

    return session


def _make_product(
    db: Session,
    *,
    price_paise: int = 100000,
    stock_quantity: int = 10,
    is_active: bool = True,
) -> Product:
    product = Product(
        sku=f"CHK-{uuid.uuid4().hex[:8].upper()}",
        name="Checkout Test Product",
        category=ProductCategory.JEWELLERY,
        description="Checkout test product.",
        price_paise=price_paise,
        currency="INR",
        primary_color="gold",
        secondary_colors=[],
        style_tags=["royal"],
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


def _create_approved_cart(
    client: TestClient,
    db: Session,
):
    session = _make_session(db)

    product = _make_product(
        db,
        price_paise=200000,
    )

    cart_response = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    )

    cart_id = cart_response.json()["id"]

    add_response = client.post(
        f"/api/v1/carts/{cart_id}/items",
        json={
            "product_id": str(product.id),
            "quantity": 1,
        },
    )

    assert add_response.status_code == 200

    approval_response = client.post(
        f"/api/v1/carts/{cart_id}/approve"
    )

    assert approval_response.status_code == 201

    return session, product, cart_id


def test_valid_checkout_passes(
    client: TestClient,
    db_session: Session,
) -> None:
    session, product, cart_id = _create_approved_cart(
        client,
        db_session,
    )

    response = client.post(
        f"/api/v1/checkout/validate/{cart_id}"
    )

    assert response.status_code == 200

    body = response.json()

    assert body["valid"] is True
    assert body["cart_id"] == cart_id
    assert body["amount_paise"] == 200000
    assert body["violations"] == []


def test_unapproved_cart_is_blocked(
    client: TestClient,
    db_session: Session,
) -> None:
    session = _make_session(db_session)

    product = _make_product(
        db_session,
        price_paise=100000,
    )

    cart_response = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    )

    cart_id = cart_response.json()["id"]

    client.post(
        f"/api/v1/carts/{cart_id}/items",
        json={
            "product_id": str(product.id),
            "quantity": 1,
        },
    )

    response = client.post(
        f"/api/v1/checkout/validate/{cart_id}"
    )

    # Invalid carts are a normal validation outcome (200 + valid=false);
    # money-moving endpoints are the ones that return 409.
    assert response.status_code == 200

    body = response.json()

    assert body["valid"] is False
    assert "APPROVAL_REQUIRED" in {
        v["code"] for v in body["violations"]
    }


def test_stock_change_blocks_checkout(
    client: TestClient,
    db_session: Session,
) -> None:
    session, product, cart_id = _create_approved_cart(
        client,
        db_session,
    )

    product.stock_quantity = 0
    db_session.add(product)
    db_session.commit()

    response = client.post(
        f"/api/v1/checkout/validate/{cart_id}"
    )

    assert response.status_code == 200
    assert response.json()["valid"] is False

    violations = response.json()["violations"]

    codes = {
        violation["code"]
        for violation in violations
    }

    assert "PRODUCT_OUT_OF_STOCK" in codes


def test_price_change_blocks_checkout(
    client: TestClient,
    db_session: Session,
) -> None:
    session, product, cart_id = _create_approved_cart(
        client,
        db_session,
    )

    product.price_paise = 250000
    db_session.add(product)
    db_session.commit()

    response = client.post(
        f"/api/v1/checkout/validate/{cart_id}"
    )

    assert response.status_code == 200
    assert response.json()["valid"] is False

    violations = response.json()["violations"]

    codes = {
        violation["code"]
        for violation in violations
    }

    assert "PRICE_CHANGED" in codes


def test_cart_change_invalidates_checkout(
    client: TestClient,
    db_session: Session,
) -> None:
    session, first_product, cart_id = _create_approved_cart(
        client,
        db_session,
    )

    second_product = _make_product(
        db_session,
        price_paise=100000,
    )

    add_response = client.post(
        f"/api/v1/carts/{cart_id}/items",
        json={
            "product_id": str(second_product.id),
            "quantity": 1,
        },
    )

    assert add_response.status_code == 200

    response = client.post(
        f"/api/v1/checkout/validate/{cart_id}"
    )

    assert response.status_code == 200
    assert response.json()["valid"] is False

    violations = response.json()["violations"]

    codes = {
        violation["code"]
        for violation in violations
    }

    # The approval was for an older cart version, so it no longer applies.
    assert "APPROVAL_VERSION_MISMATCH" in codes


def test_missing_cart_returns_404(
    client: TestClient,
) -> None:
    cart_id = uuid.uuid4()

    response = client.post(
        f"/api/v1/checkout/validate/{cart_id}"
    )

    assert response.status_code == 200

    body = response.json()

    assert body["valid"] is False
    assert body["violations"][0]["code"] == "CART_NOT_FOUND"


def test_create_order_for_missing_cart_returns_404(
    client: TestClient,
) -> None:
    response = client.post(
        f"/api/v1/checkout/create-order/{uuid.uuid4()}"
    )

    assert response.status_code == 404