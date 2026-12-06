"""Tests for cart approval behavior."""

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
) -> Product:
    product = Product(
        sku=f"APP-{uuid.uuid4().hex[:8].upper()}",
        name="Approval Test Product",
        category=ProductCategory.JEWELLERY,
        description="Approval test product.",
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


def _create_cart_with_product(
    client: TestClient,
    db: Session,
):
    session = _make_session(db)
    product = _make_product(
        db,
        price_paise=250000,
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

    return session, product, cart_id


def test_approve_cart(
    client: TestClient,
    db_session: Session,
) -> None:
    session, product, cart_id = _create_cart_with_product(
        client,
        db_session,
    )

    response = client.post(
        f"/api/v1/carts/{cart_id}/approve"
    )

    assert response.status_code == 201

    body = response.json()

    assert body["cart_id"] == cart_id
    assert body["cart_version"] == 2
    assert body["approved_amount_paise"] == 250000
    assert body["status"] == "ACTIVE"


def test_empty_cart_cannot_be_approved(
    client: TestClient,
    db_session: Session,
) -> None:
    session = _make_session(db_session)

    cart_response = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    )

    cart_id = cart_response.json()["id"]

    response = client.post(
        f"/api/v1/carts/{cart_id}/approve"
    )

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "EMPTY_CART"


def test_cart_change_invalidates_approval(
    client: TestClient,
    db_session: Session,
) -> None:
    session, first_product, cart_id = _create_cart_with_product(
        client,
        db_session,
    )

    approval_response = client.post(
        f"/api/v1/carts/{cart_id}/approve"
    )

    assert approval_response.status_code == 201
    assert approval_response.json()["status"] == "ACTIVE"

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
    assert add_response.json()["version"] == 3

    approval = client.get(
        f"/api/v1/carts/{cart_id}/approval"
    )

    assert approval.status_code == 200
    assert approval.json()["status"] == "INVALIDATED"
    assert approval.json()["invalidated_at"] is not None


def test_rejected_cart_change_does_not_invalidate_approval(
    client: TestClient,
    db_session: Session,
) -> None:
    session = _make_session(
        db_session,
        budget_paise=300000,
    )

    first_product = _make_product(
        db_session,
        price_paise=200000,
    )

    cart_response = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    )

    cart_id = cart_response.json()["id"]

    client.post(
        f"/api/v1/carts/{cart_id}/items",
        json={
            "product_id": str(first_product.id),
            "quantity": 1,
        },
    )

    approval_response = client.post(
        f"/api/v1/carts/{cart_id}/approve"
    )

    assert approval_response.status_code == 201

    expensive_product = _make_product(
        db_session,
        price_paise=200000,
    )

    rejected = client.post(
        f"/api/v1/carts/{cart_id}/items",
        json={
            "product_id": str(expensive_product.id),
            "quantity": 1,
        },
    )

    assert rejected.status_code == 409

    approval = client.get(
        f"/api/v1/carts/{cart_id}/approval"
    )

    assert approval.status_code == 200
    assert approval.json()["status"] == "ACTIVE"


def test_second_approval_invalidates_first(
    client: TestClient,
    db_session: Session,
) -> None:
    session, product, cart_id = _create_cart_with_product(
        client,
        db_session,
    )

    first = client.post(
        f"/api/v1/carts/{cart_id}/approve"
    )

    assert first.status_code == 201

    second = client.post(
        f"/api/v1/carts/{cart_id}/approve"
    )

    assert second.status_code == 201

    assert first.json()["id"] != second.json()["id"]

    latest = client.get(
        f"/api/v1/carts/{cart_id}/approval"
    )

    assert latest.status_code == 200
    assert latest.json()["id"] == second.json()["id"]
    assert latest.json()["status"] == "ACTIVE"