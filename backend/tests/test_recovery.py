"""Tests for checkout failure recovery."""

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
    category=ProductCategory.JEWELLERY,
    price_paise: int = 100000,
    stock_quantity: int = 10,
) -> Product:
    product = Product(
        sku=f"REC-{uuid.uuid4().hex[:8].upper()}",
        name="Recovery Test Product",
        category=category,
        description="Recovery test product.",
        price_paise=price_paise,
        currency="INR",
        primary_color="gold",
        secondary_colors=[],
        style_tags=["royal"],
        occasion_tags=["wedding"],
        material="test",
        stock_quantity=stock_quantity,
        image_url=None,
        is_active=True,
    )

    db.add(product)
    db.commit()
    db.refresh(product)

    return product


def _approved_cart(
    client: TestClient,
    db: Session,
):
    session = _make_session(db)

    product = _make_product(
        db,
        price_paise=200000,
    )

    replacement = _make_product(
        db,
        price_paise=180000,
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

    approval = client.post(
        f"/api/v1/carts/{cart_id}/approve"
    )

    assert approval.status_code == 201

    return (
        session,
        product,
        replacement,
        cart_id,
    )


def test_out_of_stock_generates_recovery_plan(
    client: TestClient,
    db_session: Session,
) -> None:
    (
        session,
        product,
        replacement,
        cart_id,
    ) = _approved_cart(
        client,
        db_session,
    )

    product.stock_quantity = 0

    db_session.add(product)
    db_session.commit()

    response = client.get(
        f"/api/v1/checkout/recovery/{cart_id}"
    )

    assert response.status_code == 200

    body = response.json()

    assert body["recovery_required"] is True

    codes = {
        issue["code"]
        for issue in body["issues"]
    }

    assert "PRODUCT_OUT_OF_STOCK" in codes

    candidate_ids = {
        candidate["product_id"]
        for candidate in body["candidates"]
    }

    assert str(replacement.id) in candidate_ids


def test_recovery_replacement_invalidates_old_approval(
    client: TestClient,
    db_session: Session,
) -> None:
    (
        session,
        product,
        replacement,
        cart_id,
    ) = _approved_cart(
        client,
        db_session,
    )

    product.stock_quantity = 0

    db_session.add(product)
    db_session.commit()

    response = client.post(
        f"/api/v1/checkout/recovery/{cart_id}/apply",
        json={
            "old_product_id": str(product.id),
            "replacement_product_id": str(
                replacement.id
            ),
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["approval_required"] is True
    assert body["cart_version"] == 3

    approval = client.get(
        f"/api/v1/carts/{cart_id}/approval"
    )

    assert approval.status_code == 200

    assert (
        approval.json()["status"]
        == "INVALIDATED"
    )


def test_recovered_cart_can_be_reapproved(
    client: TestClient,
    db_session: Session,
) -> None:
    (
        session,
        product,
        replacement,
        cart_id,
    ) = _approved_cart(
        client,
        db_session,
    )

    product.stock_quantity = 0

    db_session.add(product)
    db_session.commit()

    recovery = client.post(
        f"/api/v1/checkout/recovery/{cart_id}/apply",
        json={
            "old_product_id": str(product.id),
            "replacement_product_id": str(
                replacement.id
            ),
        },
    )

    assert recovery.status_code == 200

    approval = client.post(
        f"/api/v1/carts/{cart_id}/approve"
    )

    assert approval.status_code == 201

    assert approval.json()["status"] == "ACTIVE"

    assert (
        approval.json()["cart_version"]
        == recovery.json()["cart_version"]
    )