from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit_event import (
    AuditActorType,
    AuditEventType,
)
from app.models.order import Order, OrderStatus
from app.services.approval_service import (
    mark_active_approval_used,
)
from app.services.audit_service import log_event
from app.services.razorpay_service import (
    RazorpaySignatureVerificationError,
    verify_payment_signature,
)


class PaymentOrderNotFoundError(Exception):
    pass


class PaymentAlreadyProcessedError(Exception):
    pass


class PaymentVerificationFailedError(Exception):
    pass


def get_order(
    db: Session,
    local_order_id: UUID,
) -> Order | None:
    return db.scalar(
        select(Order).where(
            Order.id == local_order_id
        )
    )


def verify_and_complete_payment(
    db: Session,
    *,
    local_order_id: UUID,
    razorpay_payment_id: str,
    razorpay_signature: str,
) -> Order:
    order = get_order(
        db,
        local_order_id,
    )

    if order is None:
        raise PaymentOrderNotFoundError

    # Idempotent success handling.
    if order.status == OrderStatus.PAID:
        if (
            order.razorpay_payment_id
            == razorpay_payment_id
        ):
            return order

        raise PaymentAlreadyProcessedError

    try:
        # IMPORTANT:
        # use razorpay_order_id stored in OUR database,
        # not an order id supplied by the frontend.
        verify_payment_signature(
            razorpay_order_id=order.razorpay_order_id,
            razorpay_payment_id=razorpay_payment_id,
            razorpay_signature=razorpay_signature,
        )

    except RazorpaySignatureVerificationError as exc:
        order.status = OrderStatus.FAILED
        order.failed_at = datetime.now(timezone.utc)

        db.add(order)

        log_event(
            db,
            session_id=order.session_id,
            event_type=AuditEventType.PAYMENT_FAILED,
            actor_type=AuditActorType.PAYMENT_PROVIDER,
            message="Razorpay payment signature verification failed.",
            metadata={
                "local_order_id": str(order.id),
                "razorpay_order_id": order.razorpay_order_id,
                "razorpay_payment_id": razorpay_payment_id,
                "reason": "SIGNATURE_VERIFICATION_FAILED",
            },
            commit=False,
        )

        db.commit()

        raise PaymentVerificationFailedError from exc

    order.razorpay_payment_id = razorpay_payment_id
    order.razorpay_signature = razorpay_signature
    order.status = OrderStatus.PAID
    order.paid_at = datetime.now(timezone.utc)

    db.add(order)

    mark_active_approval_used(
        db,
        order.cart_id,
        commit=False,
    )

    log_event(
        db,
        session_id=order.session_id,
        event_type=AuditEventType.PAYMENT_SUCCESS,
        actor_type=AuditActorType.PAYMENT_PROVIDER,
        message="Razorpay Test Mode payment verified successfully.",
        metadata={
            "local_order_id": str(order.id),
            "razorpay_order_id": order.razorpay_order_id,
            "razorpay_payment_id": razorpay_payment_id,
            "amount_paise": order.amount_paise,
            "currency": order.currency,
        },
        commit=False,
    )

    db.commit()
    db.refresh(order)

    return order