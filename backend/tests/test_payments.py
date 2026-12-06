"""Tests for Razorpay order creation and payment verification."""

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
    price_paise: int = 200000,
) -> Product:
    product = Product(
        sku=f"PAY-{uuid.uuid4().hex[:8].upper()}",
        name="Payment Test Product",
        category=ProductCategory.JEWELLERY,
        description="Payment test product.",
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


def _approved_cart(
    client: TestClient,
    db: Session,
):
    session = _make_session(db)

    product = _make_product(db)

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

    return session, product, cart_id


def test_create_razorpay_order_uses_backend_amount(
    client: TestClient,
    db_session: Session,
    monkeypatch,
) -> None:
    session, product, cart_id = _approved_cart(
        client,
        db_session,
    )

    def fake_create_order(
        *,
        amount_paise: int,
        receipt: str,
        notes: dict | None = None,
    ) -> dict:
        assert amount_paise == product.price_paise

        return {
            "id": "order_test_123",
            "amount": amount_paise,
            "currency": "INR",
        }

    monkeypatch.setattr(
        "app.services.checkout_service.create_razorpay_order",
        fake_create_order,
    )

    monkeypatch.setattr(
        "app.services.checkout_service.get_public_key_id",
        lambda: "rzp_test_fake",
    )

    response = client.post(
        f"/api/v1/checkout/create-order/{cart_id}"
    )

    assert response.status_code == 201

    body = response.json()

    assert body["amount_paise"] == product.price_paise
    assert body["razorpay_order_id"] == "order_test_123"
    assert body["key_id"] == "rzp_test_fake"
    assert body["status"] == "PAYMENT_PENDING"


def test_unapproved_cart_cannot_create_payment_order(
    client: TestClient,
    db_session: Session,
) -> None:
    session = _make_session(db_session)

    product = _make_product(db_session)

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
        f"/api/v1/checkout/create-order/{cart_id}"
    )

    assert response.status_code == 409

    assert (
        response.json()["detail"]["code"]
        == "APPROVAL_REQUIRED"
    )


def test_verify_payment_marks_order_paid(
    client: TestClient,
    db_session: Session,
    monkeypatch,
) -> None:
    session, product, cart_id = _approved_cart(
        client,
        db_session,
    )

    monkeypatch.setattr(
        "app.services.checkout_service.create_razorpay_order",
        lambda **kwargs: {
            "id": "order_test_paid",
            "amount": kwargs["amount_paise"],
            "currency": "INR",
        },
    )

    monkeypatch.setattr(
        "app.services.checkout_service.get_public_key_id",
        lambda: "rzp_test_fake",
    )

    create_response = client.post(
        f"/api/v1/checkout/create-order/{cart_id}"
    )

    local_order_id = create_response.json()[
        "local_order_id"
    ]

    monkeypatch.setattr(
        "app.services.payment_service.verify_payment_signature",
        lambda **kwargs: None,
    )

    verify_response = client.post(
        "/api/v1/payments/verify",
        json={
            "local_order_id": local_order_id,
            "razorpay_payment_id": "pay_test_123",
            "razorpay_signature": "fake_signature",
        },
    )

    assert verify_response.status_code == 200

    body = verify_response.json()

    assert body["success"] is True
    assert body["order_status"] == "PAID"
    assert body["razorpay_payment_id"] == "pay_test_123"


def test_invalid_signature_is_rejected(
    client: TestClient,
    db_session: Session,
    monkeypatch,
) -> None:
    session, product, cart_id = _approved_cart(
        client,
        db_session,
    )

    monkeypatch.setattr(
        "app.services.checkout_service.create_razorpay_order",
        lambda **kwargs: {
            "id": "order_test_failed",
            "amount": kwargs["amount_paise"],
            "currency": "INR",
        },
    )

    monkeypatch.setattr(
        "app.services.checkout_service.get_public_key_id",
        lambda: "rzp_test_fake",
    )

    create_response = client.post(
        f"/api/v1/checkout/create-order/{cart_id}"
    )

    local_order_id = create_response.json()[
        "local_order_id"
    ]

    from app.services.razorpay_service import (
        RazorpaySignatureVerificationError,
    )

    def fail_verification(**kwargs):
        raise RazorpaySignatureVerificationError(
            "invalid"
        )

    monkeypatch.setattr(
        "app.services.payment_service.verify_payment_signature",
        fail_verification,
    )

    response = client.post(
        "/api/v1/payments/verify",
        json={
            "local_order_id": local_order_id,
            "razorpay_payment_id": "pay_fake",
            "razorpay_signature": "invalid",
        },
    )

    assert response.status_code == 400

    assert (
        response.json()["detail"]["code"]
        == "PAYMENT_SIGNATURE_INVALID"
    )