from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.audit_event import (
    AuditEvent,
    AuditEventType,
)
from app.models.cart import Cart, CartItem
from app.models.order import Order, OrderStatus
from app.models.product import Product
from app.models.shopping_session import ShoppingSession


def _count_audit_events(
    db: Session,
    event_type: AuditEventType,
) -> int:
    return (
        db.scalar(
            select(func.count(AuditEvent.id)).where(
                AuditEvent.event_type == event_type
            )
        )
        or 0
    )


def _as_int(
    value: Any,
    default: int = 0,
) -> int:
    if value is None:
        return default

    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _event_metadata(
    event: AuditEvent,
) -> dict:
    value = event.metadata_json

    if isinstance(value, dict):
        return value

    return {}


def _cross_sell_offer_units(
    metadata: dict,
) -> int:
    """
    Return how many actual product opportunities were
    represented by a CROSS_SELL_OFFERED audit event.

    Different versions of the cross-sell feature may
    store either an explicit count or a list of products.

    If an older event does not contain either, count the
    event itself as one offer instead of inventing data.
    """

    count_keys = (
        "offered_count",
        "candidate_count",
        "suggestion_count",
        "product_count",
    )

    for key in count_keys:
        count = _as_int(
            metadata.get(key),
            0,
        )

        if count > 0:
            return count

    list_keys = (
        "products",
        "suggestions",
        "offered_products",
        "product_ids",
        "offered_product_ids",
    )

    for key in list_keys:
        value = metadata.get(key)

        if isinstance(value, list) and value:
            return len(value)

    return 1


def _get_business_impact(
    db: Session,
) -> dict:
    """
    Build merchant business-impact metrics from the
    authoritative commerce audit trail.

    No estimated or fabricated revenue uplift is used.
    """

    relevant_types = (
        AuditEventType.APPROVAL_GRANTED,
        AuditEventType.APPROVAL_INVALIDATED,
        AuditEventType.CROSS_SELL_OFFERED,
        AuditEventType.CROSS_SELL_ACCEPTED,
        AuditEventType.RECOVERY_REPLACEMENT_APPLIED,
    )

    events = list(
        db.scalars(
            select(AuditEvent)
            .where(
                AuditEvent.event_type.in_(
                    relevant_types
                )
            )
            .order_by(
                AuditEvent.created_at.asc(),
                AuditEvent.id.asc(),
            )
        ).all()
    )

    # Latest currently valid approved snapshot per cart.
    #
    # APPROVAL_GRANTED:
    #   cart enters approved state.
    #
    # APPROVAL_INVALIDATED:
    #   cart changed, therefore old consent must not
    #   contribute to current approved-cart value.
    approved_by_cart: dict[str, int] = {}

    cross_sell_offered_count = 0
    cross_sell_accepted_count = 0
    cross_sell_added_value_paise = 0

    # Latest successful recovery value per session.
    #
    # A cart can require multiple replacements. We keep
    # only the latest post-recovery total for a session
    # so its cart value is not counted repeatedly.
    recovered_by_session: dict[str, int] = {}

    approval_invalidated_count = 0

    for event in events:
        metadata = _event_metadata(event)

        if (
            event.event_type
            == AuditEventType.APPROVAL_GRANTED
        ):
            cart_key = str(
                metadata.get("cart_id")
                or event.session_id
            )

            approved_by_cart[cart_key] = _as_int(
                metadata.get(
                    "approved_amount_paise"
                ),
                0,
            )

        elif (
            event.event_type
            == AuditEventType.APPROVAL_INVALIDATED
        ):
            approval_invalidated_count += 1

            cart_key = str(
                metadata.get("cart_id")
                or event.session_id
            )

            approved_by_cart.pop(
                cart_key,
                None,
            )

        elif (
            event.event_type
            == AuditEventType.CROSS_SELL_OFFERED
        ):
            cross_sell_offered_count += (
                _cross_sell_offer_units(
                    metadata
                )
            )

        elif (
            event.event_type
            == AuditEventType.CROSS_SELL_ACCEPTED
        ):
            cross_sell_accepted_count += 1

            added_value = _as_int(
                metadata.get(
                    "added_value_paise"
                ),
                0,
            )

            # Backward-compatible fallback if an older
            # event has totals but not added_value_paise.
            if added_value == 0:
                old_total = metadata.get(
                    "old_total_paise"
                )
                new_total = metadata.get(
                    "new_total_paise"
                )

                if (
                    old_total is not None
                    and new_total is not None
                ):
                    added_value = (
                        _as_int(new_total)
                        - _as_int(old_total)
                    )

            # Added cart value must only represent a
            # positive incremental amount.
            if added_value > 0:
                cross_sell_added_value_paise += (
                    added_value
                )

        elif (
            event.event_type
            == AuditEventType.RECOVERY_REPLACEMENT_APPLIED
        ):
            new_total = _as_int(
                metadata.get(
                    "new_total_paise"
                ),
                0,
            )

            recovered_by_session[
                str(event.session_id)
            ] = new_total

    approved_cart_count = len(
        approved_by_cart
    )

    approved_cart_value_paise = sum(
        approved_by_cart.values()
    )

    if approved_cart_count:
        average_approved_cart_value_paise = (
            approved_cart_value_paise
            // approved_cart_count
        )
    else:
        average_approved_cart_value_paise = 0

    if cross_sell_offered_count:
        cross_sell_acceptance_rate = round(
            (
                cross_sell_accepted_count
                / cross_sell_offered_count
            )
            * 100,
            2,
        )
    else:
        cross_sell_acceptance_rate = 0.0

    successful_recoveries = len(
        recovered_by_session
    )

    recovered_cart_value_paise = sum(
        recovered_by_session.values()
    )

    return {
        "approved_cart_value_paise": (
            approved_cart_value_paise
        ),
        "average_approved_cart_value_paise": (
            average_approved_cart_value_paise
        ),
        "approved_cart_count": (
            approved_cart_count
        ),
        "cross_sell_offered_count": (
            cross_sell_offered_count
        ),
        "cross_sell_accepted_count": (
            cross_sell_accepted_count
        ),
        "cross_sell_added_value_paise": (
            cross_sell_added_value_paise
        ),
        "cross_sell_acceptance_rate": (
            cross_sell_acceptance_rate
        ),
        "successful_recoveries": (
            successful_recoveries
        ),
        "recovered_cart_value_paise": (
            recovered_cart_value_paise
        ),
        "approval_invalidated_count": (
            approval_invalidated_count
        ),
    }


def get_merchant_analytics(
    db: Session,
    *,
    recent_limit: int = 10,
) -> dict:
    total_sessions = (
        db.scalar(
            select(
                func.count(
                    ShoppingSession.id
                )
            )
        )
        or 0
    )

    total_carts = (
        db.scalar(
            select(
                func.count(
                    Cart.id
                )
            )
        )
        or 0
    )

    total_orders = (
        db.scalar(
            select(
                func.count(
                    Order.id
                )
            )
        )
        or 0
    )

    paid_orders = (
        db.scalar(
            select(
                func.count(
                    Order.id
                )
            ).where(
                Order.status
                == OrderStatus.PAID
            )
        )
        or 0
    )

    total_revenue_paise = (
        db.scalar(
            select(
                func.coalesce(
                    func.sum(
                        Order.amount_paise
                    ),
                    0,
                )
            ).where(
                Order.status
                == OrderStatus.PAID
            )
        )
        or 0
    )

    if paid_orders:
        average_order_value_paise = (
            total_revenue_paise
            // paid_orders
        )
    else:
        average_order_value_paise = 0

    if total_orders:
        checkout_conversion_rate = round(
            (
                paid_orders
                / total_orders
            )
            * 100,
            2,
        )
    else:
        checkout_conversion_rate = 0.0

    checkout_blocked_count = (
        _count_audit_events(
            db,
            AuditEventType.CHECKOUT_BLOCKED,
        )
    )

    recovery_required_count = (
        _count_audit_events(
            db,
            AuditEventType.RECOVERY_REQUIRED,
        )
    )

    payment_failed_count = (
        _count_audit_events(
            db,
            AuditEventType.PAYMENT_FAILED,
        )
    )

    business_impact = (
        _get_business_impact(db)
    )

    # -------------------------------------------------
    # Recent orders
    # -------------------------------------------------

    recent_order_rows = list(
        db.scalars(
            select(Order)
            .order_by(
                Order.created_at.desc()
            )
            .limit(recent_limit)
        ).all()
    )

    recent_orders = [
        {
            "order_id": order.id,
            "session_id": order.session_id,
            "cart_id": order.cart_id,
            "amount_paise": (
                order.amount_paise
            ),
            "currency": order.currency,
            "status": (
                order.status.value
                if hasattr(
                    order.status,
                    "value",
                )
                else str(order.status)
            ),
            "razorpay_order_id": (
                order.razorpay_order_id
            ),
            "razorpay_payment_id": (
                order.razorpay_payment_id
            ),
            "created_at": (
                order.created_at
            ),
            "paid_at": (
                order.paid_at
            ),
        }
        for order in recent_order_rows
    ]

    # -------------------------------------------------
    # Recent sessions
    # -------------------------------------------------

    recent_session_rows = list(
        db.scalars(
            select(
                ShoppingSession
            )
            .order_by(
                ShoppingSession
                .created_at
                .desc()
            )
            .limit(recent_limit)
        ).all()
    )

    recent_sessions = [
        {
            "session_id": (
                session.id
            ),
            "occasion": (
                session.occasion
            ),
            "budget_paise": (
                session.budget_paise
            ),
            "status": (
                session.status.value
                if hasattr(
                    session.status,
                    "value",
                )
                else str(
                    session.status
                )
            ),
            "created_at": (
                session.created_at
            ),
        }
        for session
        in recent_session_rows
    ]

    # -------------------------------------------------
    # Category performance
    # -------------------------------------------------

    category_statement = (
        select(
            Product.category,
            func.sum(
                CartItem.quantity
            ).label(
                "quantity"
            ),
            func.sum(
                CartItem.quantity
                * CartItem.unit_price_paise
            ).label(
                "revenue_paise"
            ),
        )
        .join(
            Product,
            Product.id
            == CartItem.product_id,
        )
        .join(
            Cart,
            Cart.id
            == CartItem.cart_id,
        )
        .join(
            Order,
            Order.cart_id
            == Cart.id,
        )
        .where(
            Order.status
            == OrderStatus.PAID
        )
        .group_by(
            Product.category
        )
        .order_by(
            func.sum(
                CartItem.quantity
            ).desc()
        )
    )

    category_rows = db.execute(
        category_statement
    ).all()

    category_performance = []

    for row in category_rows:
        category = row.category

        if hasattr(
            category,
            "value",
        ):
            category = (
                category.value
            )

        category_performance.append(
            {
                "category": str(
                    category
                ),
                "quantity": int(
                    row.quantity
                    or 0
                ),
                "revenue_paise": int(
                    row.revenue_paise
                    or 0
                ),
            }
        )

    # -------------------------------------------------
    # Top occasions
    # -------------------------------------------------

    top_occasion_statement = (
        select(
            ShoppingSession.occasion,
            func.count(
                ShoppingSession.id
            ).label(
                "sessions"
            ),
        )
        .where(
            ShoppingSession
            .occasion
            .is_not(None),
            func.length(
                func.trim(
                    ShoppingSession
                    .occasion
                )
            )
            > 0,
        )
        .group_by(
            ShoppingSession.occasion
        )
        .order_by(
            func.count(
                ShoppingSession.id
            ).desc(),
            ShoppingSession
            .occasion
            .asc(),
        )
        .limit(5)
    )

    top_occasion_rows = db.execute(
        top_occasion_statement
    ).all()

    top_occasions = [
        {
            "occasion": str(
                row.occasion
            ),
            "sessions": int(
                row.sessions
                or 0
            ),
        }
        for row
        in top_occasion_rows
    ]

    return {
        "overview": {
            "total_sessions": (
                total_sessions
            ),
            "total_carts": (
                total_carts
            ),
            "total_orders": (
                total_orders
            ),
            "paid_orders": (
                paid_orders
            ),
            "total_revenue_paise": (
                total_revenue_paise
            ),
            "average_order_value_paise": (
                average_order_value_paise
            ),
            "checkout_conversion_rate": (
                checkout_conversion_rate
            ),
            "checkout_blocked_count": (
                checkout_blocked_count
            ),
            "recovery_required_count": (
                recovery_required_count
            ),
            "payment_failed_count": (
                payment_failed_count
            ),
        },
        "business_impact": (
            business_impact
        ),
        "recent_orders": (
            recent_orders
        ),
        "recent_sessions": (
            recent_sessions
        ),
        "category_performance": (
            category_performance
        ),
        "top_occasions": (
            top_occasions
        ),
    }