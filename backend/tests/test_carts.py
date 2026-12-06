"""Tests for the cart endpoints."""

import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.product import Product, ProductCategory
from app.models.shopping_session import ShoppingSession


def _make_product(db: Session, **overrides) -> Product:
    """Create one active, in-stock test product."""
    defaults = dict(
        sku=f"CART-{uuid.uuid4().hex[:8].upper()}",
        name="Cart Test Product",
        category=ProductCategory.JEWELLERY,
        description="Product used for cart tests.",
        price_paise=100000,
        currency="INR",
        primary_color="gold",
        secondary_colors=[],
        style_tags=["royal"],
        occasion_tags=["wedding"],
        material="test",
        stock_quantity=5,
        image_url=None,
        is_active=True,
    )

    defaults.update(overrides)

    product = Product(**defaults)

    db.add(product)
    db.commit()
    db.refresh(product)

    return product


def _make_session(
    db: Session,
    budget_paise: int = 1000000,
) -> ShoppingSession:
    """Create a shopping session for cart tests."""
    session = ShoppingSession(
        budget_paise=budget_paise,
        occasion="wedding",
        event_time="night",
        style_preferences=["royal"],
        priority_categories=["JEWELLERY"],
    )

    db.add(session)
    db.commit()
    db.refresh(session)

    return session


# ---------------------------------------------------------------------------
# Cart creation
# ---------------------------------------------------------------------------


def test_create_cart(
    client: TestClient,
    db_session: Session,
) -> None:
    session = _make_session(db_session)

    response = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    )

    assert response.status_code == 201

    body = response.json()

    assert body["session_id"] == str(session.id)
    assert body["version"] == 1
    assert body["status"] == "ACTIVE"

    assert body["total_paise"] == 0
    assert body["budget_paise"] == 1000000
    assert body["remaining_paise"] == 1000000
    assert body["within_budget"] is True

    assert body["items"] == []


def test_create_cart_for_missing_session_returns_404(
    client: TestClient,
) -> None:
    missing_session = uuid.uuid4()

    response = client.post(
        f"/api/v1/sessions/{missing_session}/cart"
    )

    assert response.status_code == 404


def test_create_cart_twice_returns_same_cart(
    client: TestClient,
    db_session: Session,
) -> None:
    session = _make_session(db_session)

    first = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    )

    second = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    )

    assert first.status_code == 201
    assert second.status_code == 201

    assert first.json()["id"] == second.json()["id"]


# ---------------------------------------------------------------------------
# Add product
# ---------------------------------------------------------------------------


def test_add_product_to_cart(
    client: TestClient,
    db_session: Session,
) -> None:
    session = _make_session(db_session)

    product = _make_product(
        db_session,
        price_paise=250000,
    )

    cart_response = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    )

    cart_id = cart_response.json()["id"]

    response = client.post(
        f"/api/v1/carts/{cart_id}/items",
        json={
            "product_id": str(product.id),
            "quantity": 1,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["version"] == 2
    assert body["total_paise"] == 250000
    assert body["remaining_paise"] == 750000
    assert body["within_budget"] is True

    assert len(body["items"]) == 1

    item = body["items"][0]

    assert item["product_id"] == str(product.id)
    assert item["quantity"] == 1
    assert item["unit_price_paise"] == 250000
    assert item["line_total_paise"] == 250000


def test_cart_uses_database_product_price(
    client: TestClient,
    db_session: Session,
) -> None:
    session = _make_session(db_session)

    product = _make_product(
        db_session,
        price_paise=429900,
    )

    cart_response = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    )

    cart_id = cart_response.json()["id"]

    response = client.post(
        f"/api/v1/carts/{cart_id}/items",
        json={
            "product_id": str(product.id),
            "quantity": 1,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["total_paise"] == 429900
    assert body["items"][0]["unit_price_paise"] == 429900


def test_add_product_quantity_updates_total(
    client: TestClient,
    db_session: Session,
) -> None:
    session = _make_session(db_session)

    product = _make_product(
        db_session,
        price_paise=50000,
        stock_quantity=10,
    )

    cart_response = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    )

    cart_id = cart_response.json()["id"]

    response = client.post(
        f"/api/v1/carts/{cart_id}/items",
        json={
            "product_id": str(product.id),
            "quantity": 3,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["total_paise"] == 150000
    assert body["items"][0]["quantity"] == 3
    assert body["items"][0]["line_total_paise"] == 150000


def test_add_missing_product_returns_404(
    client: TestClient,
    db_session: Session,
) -> None:
    session = _make_session(db_session)

    cart_response = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    )

    cart_id = cart_response.json()["id"]

    response = client.post(
        f"/api/v1/carts/{cart_id}/items",
        json={
            "product_id": str(uuid.uuid4()),
            "quantity": 1,
        },
    )

    assert response.status_code == 404


def test_out_of_stock_product_is_rejected(
    client: TestClient,
    db_session: Session,
) -> None:
    session = _make_session(db_session)

    product = _make_product(
        db_session,
        stock_quantity=0,
    )

    cart_response = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    )

    cart_id = cart_response.json()["id"]

    response = client.post(
        f"/api/v1/carts/{cart_id}/items",
        json={
            "product_id": str(product.id),
            "quantity": 1,
        },
    )

    assert response.status_code == 409


def test_inactive_product_is_rejected(
    client: TestClient,
    db_session: Session,
) -> None:
    session = _make_session(db_session)

    product = _make_product(
        db_session,
        is_active=False,
    )

    cart_response = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    )

    cart_id = cart_response.json()["id"]

    response = client.post(
        f"/api/v1/carts/{cart_id}/items",
        json={
            "product_id": str(product.id),
            "quantity": 1,
        },
    )

    assert response.status_code == 409


def test_duplicate_product_is_rejected(
    client: TestClient,
    db_session: Session,
) -> None:
    session = _make_session(db_session)

    product = _make_product(db_session)

    cart_response = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    )

    cart_id = cart_response.json()["id"]

    payload = {
        "product_id": str(product.id),
        "quantity": 1,
    }

    first = client.post(
        f"/api/v1/carts/{cart_id}/items",
        json=payload,
    )

    second = client.post(
        f"/api/v1/carts/{cart_id}/items",
        json=payload,
    )

    assert first.status_code == 200
    assert second.status_code == 409


# ---------------------------------------------------------------------------
# Budget state
# ---------------------------------------------------------------------------


def test_cart_rejects_over_budget_product(
    client: TestClient,
    db_session: Session,
) -> None:
    session = _make_session(
        db_session,
        budget_paise=100000,
    )

    product = _make_product(
        db_session,
        price_paise=150000,
    )

    cart_response = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    )

    cart_id = cart_response.json()["id"]

    response = client.post(
        f"/api/v1/carts/{cart_id}/items",
        json={
            "product_id": str(product.id),
            "quantity": 1,
        },
    )

    assert response.status_code == 409

    body = response.json()

    assert (
        body["detail"]["code"]
        == "BUDGET_EXCEEDED"
    )

    # Confirm rejected mutation did not change cart.
    cart_response = client.get(
        f"/api/v1/sessions/{session.id}/cart"
    )

    assert cart_response.status_code == 200

    cart = cart_response.json()

    assert cart["items"] == []
    assert cart["total_paise"] == 0
    assert cart["version"] == 1
# ---------------------------------------------------------------------------
# Remove product
# ---------------------------------------------------------------------------


def test_remove_product_from_cart(
    client: TestClient,
    db_session: Session,
) -> None:
    session = _make_session(db_session)

    product = _make_product(
        db_session,
        price_paise=75000,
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

    response = client.delete(
        f"/api/v1/carts/{cart_id}/items/{product.id}"
    )

    assert response.status_code == 200

    body = response.json()

    assert body["items"] == []
    assert body["total_paise"] == 0
    assert body["remaining_paise"] == 1000000

    # Version:
    # 1 = cart created
    # 2 = product added
    # 3 = product removed
    assert body["version"] == 3


def test_remove_missing_cart_item_returns_404(
    client: TestClient,
    db_session: Session,
) -> None:
    session = _make_session(db_session)

    cart_response = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    )

    cart_id = cart_response.json()["id"]

    response = client.delete(
        f"/api/v1/carts/{cart_id}/items/{uuid.uuid4()}"
    )

    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Replace product
# ---------------------------------------------------------------------------


def test_replace_product_recalculates_cart(
    client: TestClient,
    db_session: Session,
) -> None:
    session = _make_session(db_session)

    old_product = _make_product(
        db_session,
        sku="CART-OLD",
        price_paise=100000,
    )

    new_product = _make_product(
        db_session,
        sku="CART-NEW",
        price_paise=250000,
    )

    cart_response = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    )

    cart_id = cart_response.json()["id"]

    add_response = client.post(
        f"/api/v1/carts/{cart_id}/items",
        json={
            "product_id": str(old_product.id),
            "quantity": 1,
        },
    )

    assert add_response.status_code == 200
    assert add_response.json()["version"] == 2

    response = client.post(
        f"/api/v1/carts/{cart_id}/replace",
        json={
            "old_product_id": str(old_product.id),
            "new_product_id": str(new_product.id),
            "quantity": 1,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["version"] == 3
    assert body["total_paise"] == 250000

    assert len(body["items"]) == 1

    item = body["items"][0]

    assert item["product_id"] == str(new_product.id)
    assert item["unit_price_paise"] == 250000


def test_replace_missing_cart_item_returns_404(
    client: TestClient,
    db_session: Session,
) -> None:
    session = _make_session(db_session)

    new_product = _make_product(db_session)

    cart_response = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    )

    cart_id = cart_response.json()["id"]

    response = client.post(
        f"/api/v1/carts/{cart_id}/replace",
        json={
            "old_product_id": str(uuid.uuid4()),
            "new_product_id": str(new_product.id),
            "quantity": 1,
        },
    )

    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Get cart
# ---------------------------------------------------------------------------


def test_get_cart_by_session(
    client: TestClient,
    db_session: Session,
) -> None:
    session = _make_session(db_session)

    create_response = client.post(
        f"/api/v1/sessions/{session.id}/cart"
    )

    cart_id = create_response.json()["id"]

    response = client.get(
        f"/api/v1/sessions/{session.id}/cart"
    )

    assert response.status_code == 200

    body = response.json()

    assert body["id"] == cart_id
    assert body["session_id"] == str(session.id)