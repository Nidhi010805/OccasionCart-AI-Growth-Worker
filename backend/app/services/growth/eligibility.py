"""Deterministic eligibility rules. NO LLM is involved in any decision here.

Every rule is evaluated (no short-circuit) so the merchant can see ALL reasons
a customer was selected or skipped. The `code` is the first failing rule in
PRIORITY order.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.models.growth import (
    AbandonedCart,
    AbandonedCartStatus,
    Customer,
    FollowUpOutcome,
    GrowthGoal,
    TaskStatus,
    WorkerTask,
)

ACTIVE_TASK_STATUSES = (
    TaskStatus.PROPOSED.value,
    TaskStatus.AWAITING_APPROVAL.value,
    TaskStatus.APPROVED.value,
    TaskStatus.SENDING.value,
    TaskStatus.RETRYING.value,
)

# Order in which a failing rule becomes the headline reason.
PRIORITY = [
    "NO_CONSENT",
    "NO_CONTACT",
    "NO_OPEN_CART",
    "NO_PURCHASE_HISTORY",
    "CONTRADICTORY_DATA",
    "ACTIVE_TASK_EXISTS",
    "FOLLOWUP_COOLDOWN",
    "CART_TOO_RECENT",
    "NOT_INACTIVE",
    "ITEM_UNAVAILABLE",
    "STALE_PRICE",
]


@dataclass
class RuleCheck:
    rule: str
    passed: bool
    detail: str


@dataclass
class EligibilityResult:
    eligible: bool
    code: str
    checks: list[RuleCheck] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    @property
    def failed(self) -> list[RuleCheck]:
        return [c for c in self.checks if not c.passed]


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def latest_open_cart(customer: Customer) -> AbandonedCart | None:
    open_carts = [
        c for c in customer.abandoned_carts if c.status == AbandonedCartStatus.OPEN.value
    ]
    return max(open_carts, key=lambda c: _aware(c.abandoned_at)) if open_carts else None


def cart_freshness(cart: AbandonedCart) -> dict:
    """Compare the cart snapshot against LIVE product data.

    Shared by eligibility (before drafting) and by the worker right before a
    send (Part 3), so stale information is caught at both points.
    """
    unavailable, price_changed = [], []
    for item in cart.items:
        p = item.product
        if not p.is_active or p.stock_quantity < item.quantity:
            unavailable.append(
                {"sku": p.sku, "name": p.name, "stock": p.stock_quantity, "active": p.is_active}
            )
        if p.price_paise != item.unit_price_paise:
            price_changed.append(
                {
                    "sku": p.sku,
                    "name": p.name,
                    "snapshot_paise": item.unit_price_paise,
                    "live_paise": p.price_paise,
                }
            )
    return {
        "fresh": not unavailable and not price_changed,
        "unavailable": unavailable,
        "price_changed": price_changed,
    }


def purchased_since_abandon(customer: Customer, cart: AbandonedCart) -> list[str]:
    """SKUs from the cart that the customer bought AFTER abandoning it."""
    cart_pids = {str(i.product_id): i.product.sku for i in cart.items}
    found: list[str] = []
    for order in customer.orders:
        if _aware(order.ordered_at) > _aware(cart.abandoned_at):
            for it in order.items:
                if it.get("product_id") in cart_pids:
                    found.append(cart_pids[it["product_id"]])
    return sorted(set(found))


def evaluate(
    db: Session,
    customer: Customer,
    cart: AbandonedCart | None,
    goal: str,
    *,
    now: datetime | None = None,
    settings: Settings | None = None,
) -> EligibilityResult:
    s = settings or get_settings()
    now = now or datetime.now(timezone.utc)
    checks: list[RuleCheck] = []
    warnings: list[str] = []

    def add(rule: str, passed: bool, detail: str) -> None:
        checks.append(RuleCheck(rule, passed, detail))

    # --- rules common to every goal --------------------------------------
    opted_out = any(f.outcome == FollowUpOutcome.OPTED_OUT.value for f in customer.follow_ups)
    consent_ok = customer.messaging_consent is True and not opted_out
    add(
        "NO_CONSENT",
        consent_ok,
        "Customer has opted in."
        if consent_ok
        else "Messaging consent is "
        + ("revoked after a follow-up." if opted_out else repr(customer.messaging_consent))
        + "; unknown or opted-out is never contacted.",
    )
    add(
        "NO_CONTACT",
        bool(customer.phone),
        "Phone number on file." if customer.phone else "No phone number on file.",
    )

    last_sent = max((_aware(f.sent_at) for f in customer.follow_ups), default=None)
    cooldown = timedelta(days=s.growth_followup_cooldown_days)
    in_cooldown = last_sent is not None and now - last_sent < cooldown
    add(
        "FOLLOWUP_COOLDOWN",
        not in_cooldown,
        f"Last follow-up {(now - last_sent).days} day(s) ago; cooldown is "
        f"{s.growth_followup_cooldown_days} days."
        if in_cooldown
        else "No follow-up inside the cooldown window.",
    )

    active_task = db.scalars(
        select(WorkerTask.id).where(
            WorkerTask.customer_id == customer.id,
            WorkerTask.status.in_(ACTIVE_TASK_STATUSES),
        )
    ).first()
    add(
        "ACTIVE_TASK_EXISTS",
        active_task is None,
        "Another worker task for this customer is still in progress."
        if active_task
        else "No in-progress task for this customer.",
    )

    # --- goal specific rules ----------------------------------------------
    if goal == GrowthGoal.RECOVER_ABANDONED_CARTS.value:
        has_cart = cart is not None and cart.status == AbandonedCartStatus.OPEN.value
        add(
            "NO_OPEN_CART",
            has_cart,
            "Open abandoned cart found." if has_cart else "Customer has no open abandoned cart.",
        )
        if has_cart:
            age = now - _aware(cart.abandoned_at)
            min_age = timedelta(hours=s.growth_abandoned_min_hours)
            add(
                "CART_TOO_RECENT",
                age >= min_age,
                f"Cart abandoned {int(age.total_seconds() // 3600)}h ago; minimum is "
                f"{s.growth_abandoned_min_hours}h.",
            )
            bought = purchased_since_abandon(customer, cart)
            add(
                "CONTRADICTORY_DATA",
                not bought,
                "Cart is open but the customer already bought: " + ", ".join(bought) + "."
                if bought
                else "No purchase of cart items after abandonment.",
            )
            fr = cart_freshness(cart)
            add(
                "ITEM_UNAVAILABLE",
                not fr["unavailable"],
                "Unavailable now: " + ", ".join(u["name"] for u in fr["unavailable"]) + "."
                if fr["unavailable"]
                else "All cart items are in stock and active.",
            )
            add(
                "STALE_PRICE",
                not fr["price_changed"],
                "Price changed since cart was saved: "
                + ", ".join(
                    f"{p['name']} ({p['snapshot_paise']}->{p['live_paise']} paise)"
                    for p in fr["price_changed"]
                )
                if fr["price_changed"]
                else "Cart prices match live prices.",
            )
    elif goal == GrowthGoal.INCREASE_REPEAT_PURCHASES.value:
        orders = sorted(customer.orders, key=lambda o: _aware(o.ordered_at))
        add(
            "NO_PURCHASE_HISTORY",
            bool(orders),
            f"{len(orders)} past order(s)." if orders else "No past purchases recorded.",
        )
        if orders:
            idle = (now - _aware(orders[-1].ordered_at)).days
            add(
                "NOT_INACTIVE",
                idle >= s.growth_inactive_days,
                f"Last purchase {idle} day(s) ago; inactive threshold is "
                f"{s.growth_inactive_days} days.",
            )
    else:
        raise ValueError(f"Unknown goal: {goal}")

    if not customer.name:
        warnings.append("MISSING_NAME")
    if not customer.orders:
        warnings.append("NO_PURCHASE_HISTORY")

    failed_rules = {c.rule for c in checks if not c.passed}
    code = next((r for r in PRIORITY if r in failed_rules), "ELIGIBLE")
    return EligibilityResult(eligible=not failed_rules, code=code, checks=checks, warnings=warnings)


def find_candidates(
    db: Session, goal: str
) -> list[tuple[Customer, AbandonedCart | None]]:
    """Customers worth evaluating for a goal (cheap pre-filter; the real
    decision is made by `evaluate`)."""
    customers = db.scalars(select(Customer).order_by(Customer.external_ref)).all()
    out: list[tuple[Customer, AbandonedCart | None]] = []
    for c in customers:
        if goal == GrowthGoal.RECOVER_ABANDONED_CARTS.value:
            cart = latest_open_cart(c)
            if cart is not None:
                out.append((c, cart))
        elif goal == GrowthGoal.INCREASE_REPEAT_PURCHASES.value:
            if c.orders:
                out.append((c, None))
    return out