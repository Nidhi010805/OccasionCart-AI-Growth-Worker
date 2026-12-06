"""Customer context retrieval.

Builds a JSON-serialisable snapshot of what is ACTUALLY known about a customer
and, just as importantly, what is NOT known (`data_gaps`) or inconsistent
(`contradictions`). Nothing here is inferred or invented: preferences come only
from real past orders, and an empty history yields empty preferences.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.growth import AbandonedCart, Customer, FollowUpOutcome
from app.services.growth import memory
from app.services.growth.eligibility import _aware, cart_freshness, purchased_since_abandon


def build_context(
    db: Session,
    customer: Customer,
    cart: AbandonedCart | None,
    *,
    now: datetime | None = None,
) -> dict:
    now = now or datetime.now(timezone.utc)
    gaps: list[dict] = []
    contradictions: list[dict] = []

    # --- profile ----------------------------------------------------------
    if not customer.name:
        gaps.append({"code": "MISSING_NAME", "detail": "No customer name; do not address by name."})
    if not customer.phone:
        gaps.append({"code": "MISSING_PHONE", "detail": "No phone number on file."})
    if customer.messaging_consent is None:
        gaps.append({"code": "NO_CONSENT_RECORD", "detail": "Consent status is unknown."})

    profile = {
        "id": str(customer.id),
        "ref": customer.external_ref,
        "name": customer.name,
        "has_phone": bool(customer.phone),
        "messaging_consent": customer.messaging_consent,
        "is_synthetic": customer.is_synthetic,
    }

    # --- purchases --------------------------------------------------------
    orders = sorted(customer.orders, key=lambda o: _aware(o.ordered_at))
    category_counts: Counter[str] = Counter()
    for o in orders:
        for it in o.items:
            category_counts[it["category"]] += it.get("quantity", 1)

    last_order_at = _aware(orders[-1].ordered_at) if orders else None
    avg_gap_days = None
    if len(orders) >= 2:
        gaps_d = [
            (_aware(b.ordered_at) - _aware(a.ordered_at)).days for a, b in zip(orders, orders[1:])
        ]
        avg_gap_days = round(sum(gaps_d) / len(gaps_d), 1)

    purchases = {
        "order_count": len(orders),
        "total_spent_paise": sum(o.total_paise for o in orders),
        "last_purchase_at": last_order_at.isoformat() if last_order_at else None,
        "days_since_last_purchase": (now - last_order_at).days if last_order_at else None,
        # Needs >=2 orders; otherwise it is genuinely unknown, not guessed.
        "avg_days_between_orders": avg_gap_days,
        # Derived ONLY from real past orders.
        "preferred_categories": dict(category_counts.most_common()),
        "recent_orders": [
            {
                "order_ref": o.order_ref,
                "ordered_at": _aware(o.ordered_at).isoformat(),
                "items": [i["name"] for i in o.items],
            }
            for o in reversed(orders[-3:])
        ],
    }
    if not orders:
        gaps.append({"code": "NO_PURCHASE_HISTORY", "detail": "No past purchases recorded."})
        gaps.append(
            {"code": "NO_PREFERENCE_DATA", "detail": "No basis for product preferences."}
        )

    # --- abandoned cart ----------------------------------------------------
    cart_ctx = None
    if cart is not None:
        fr = cart_freshness(cart)
        bought = purchased_since_abandon(customer, cart)
        if bought:
            contradictions.append(
                {
                    "code": "CART_ITEM_ALREADY_PURCHASED",
                    "detail": "Cart is open but these items were bought after abandonment: "
                    + ", ".join(bought),
                }
            )
        item_sum = sum(i.unit_price_paise * i.quantity for i in cart.items)
        if item_sum != cart.total_paise:
            contradictions.append(
                {
                    "code": "CART_TOTAL_MISMATCH",
                    "detail": f"Stored total {cart.total_paise} != item sum {item_sum} paise.",
                }
            )
        cart_ctx = {
            "id": str(cart.id),
            "status": cart.status,
            "occasion": cart.occasion,
            "abandoned_at": _aware(cart.abandoned_at).isoformat(),
            "hours_since_abandoned": int((now - _aware(cart.abandoned_at)).total_seconds() // 3600),
            "total_paise": cart.total_paise,
            "freshness": fr,
            "items": [
                {
                    "product_id": str(i.product_id),
                    "sku": i.product.sku,
                    "name": i.product.name,
                    "category": i.product.category.value,
                    "quantity": i.quantity,
                    "snapshot_price_paise": i.unit_price_paise,
                    "live_price_paise": i.product.price_paise,
                    "in_stock": i.product.is_active and i.product.stock_quantity >= i.quantity,
                }
                for i in cart.items
            ],
        }

    # --- follow-up history ---------------------------------------------------
    fups = sorted(customer.follow_ups, key=lambda f: _aware(f.sent_at))
    outcomes = Counter(f.outcome for f in fups)
    follow_ups = {
        "count": len(fups),
        "last_sent_at": _aware(fups[-1].sent_at).isoformat() if fups else None,
        "last_outcome": fups[-1].outcome if fups else None,
        "outcome_counts": dict(outcomes),
        "opted_out": outcomes.get(FollowUpOutcome.OPTED_OUT.value, 0) > 0,
    }

    return {
        "profile": profile,
        "purchases": purchases,
        "abandoned_cart": cart_ctx,
        "follow_ups": follow_ups,
        "memory": memory.recall_all(db, customer.id),
        "data_gaps": gaps,
        "contradictions": contradictions,
    }