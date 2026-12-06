"""Seed SYNTHETIC demo customers for the AI Growth Worker.

Everything created here is fake: customer refs start with "DEMO-", phone
numbers are invalid placeholders, and rows carry is_synthetic=True. Products
and prices are REAL rows from the existing catalog (run seed_products first).

Each customer exists to exercise one specific rule or edge case:

  DEMO-1001 Rahul   eligible abandoned cart, purchase history
  DEMO-1002 Priya   eligible, recent purchase + one old successful follow-up
  DEMO-1003 Aman    cart price snapshot is OLDER than the live price (stale)
  DEMO-1004 Neha    cart contains a currently out-of-stock product
  DEMO-1005 Karan   abandoned cart but opted OUT of messaging
  DEMO-1006 (none)  missing name/history -> no unsupported personalisation
  DEMO-1007 Vikram  inactive 90+ days, no cart -> repeat-purchase opportunity
  DEMO-1008 Sana    already followed up 2 days ago -> cooldown / duplicate guard
  DEMO-1009 Rohit   open cart but he bought the same item since -> contradictory
  DEMO-1010 Divya   consented but no phone number -> cannot be contacted
  DEMO-1011 Arjun   cart abandoned only 3 hours ago -> too recent

Usage (from backend/):
    python -m scripts.seed_growth_demo           # add missing demo rows
    python -m scripts.seed_growth_demo --reset   # wipe demo + worker data, reseed
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.growth import (
    AbandonedCart,
    AbandonedCartItem,
    AbandonedCartStatus,
    Customer,
    CustomerOrder,
    FollowUpHistory,
    FollowUpOutcome,
    WorkerRun,
)
from app.models.product import Product, ProductCategory

NOW = datetime.now(timezone.utc)


def ago(days: float = 0, hours: float = 0) -> datetime:
    return NOW - timedelta(days=days, hours=hours)


def _healthy(db: Session, category: ProductCategory, n: int, offset: int = 0) -> list[Product]:
    rows = db.scalars(
        select(Product)
        .where(
            Product.category == category,
            Product.is_active.is_(True),
            Product.stock_quantity > 5,
        )
        .order_by(Product.sku)
        .offset(offset)
        .limit(n)
    ).all()
    if len(rows) < n:
        raise RuntimeError("Catalog too small - run `python -m scripts.seed_products` first.")
    return list(rows)


def _out_of_stock(db: Session) -> Product:
    p = db.scalars(
        select(Product)
        .where(Product.is_active.is_(True), Product.stock_quantity == 0)
        .order_by(Product.sku)
        .limit(1)
    ).first()
    if p is None:
        raise RuntimeError("No out-of-stock product in catalog for the DEMO-1004 scenario.")
    return p


def _order_items(products: list[Product]) -> list[dict]:
    return [
        {
            "product_id": str(p.id),
            "sku": p.sku,
            "name": p.name,
            "category": p.category.value,
            "quantity": 1,
            "unit_price_paise": p.price_paise,
        }
        for p in products
    ]


def _add_order(c: Customer, ref: str, products: list[Product], when: datetime) -> CustomerOrder:
    items = _order_items(products)
    o = CustomerOrder(
        order_ref=ref,
        total_paise=sum(i["unit_price_paise"] * i["quantity"] for i in items),
        items=items,
        ordered_at=when,
    )
    c.orders.append(o)
    return o


def _add_cart(
    c: Customer,
    products: list[Product],
    when: datetime,
    occasion: str | None = None,
    snapshot_factor: float = 1.0,
) -> AbandonedCart:
    cart = AbandonedCart(
        status=AbandonedCartStatus.OPEN.value,
        abandoned_at=when,
        occasion=occasion,
        total_paise=0,
    )
    total = 0
    for p in products:
        snap = int(round(p.price_paise * snapshot_factor))
        cart.items.append(AbandonedCartItem(product_id=p.id, quantity=1, unit_price_paise=snap))
        total += snap
    cart.total_paise = total
    c.abandoned_carts.append(cart)
    return cart


def _customer(ref: str, name, phone, consent, email=None) -> Customer:
    return Customer(
        external_ref=ref,
        name=name,
        phone=phone,
        email=email,
        messaging_consent=consent,
        is_synthetic=True,
    )


def reset(db: Session) -> None:
    """Delete all worker data and all synthetic customers (cascade)."""
    db.execute(delete(WorkerRun))  # cascades tasks, events, outbound messages
    db.flush()
    db.execute(delete(Customer).where(Customer.is_synthetic.is_(True)))
    db.commit()
    print("Reset: removed worker runs and synthetic customers.")


def seed(db: Session) -> int:
    existing = set(db.scalars(select(Customer.external_ref)).all())
    jew = _healthy(db, ProductCategory.JEWELLERY, 6)
    clu = _healthy(db, ProductCategory.CLUTCH, 4)
    foot = _healthy(db, ProductCategory.FOOTWEAR, 4)
    mk = _healthy(db, ProductCategory.MAKEUP, 4)
    acc = _healthy(db, ProductCategory.ACCESSORY, 4)
    outf = _healthy(db, ProductCategory.OUTFIT, 6)
    oos = _out_of_stock(db)

    created: list[Customer] = []

    def add(c: Customer) -> Customer | None:
        if c.external_ref in existing:
            return None
        db.add(c)
        created.append(c)
        return c

    # 1001 Rahul - clean eligible case
    if c := add(_customer("DEMO-1001", "Rahul Sharma", "+91 00000 01001", True)):
        _add_order(c, "DEMO-ORD-1001-A", [foot[0]], ago(days=80))
        _add_order(c, "DEMO-ORD-1001-B", [mk[0], acc[0]], ago(days=35))
        _add_cart(c, [jew[0], clu[0]], ago(hours=48), occasion="wedding")

    # 1002 Priya - recent buyer, one old follow-up that converted
    if c := add(_customer("DEMO-1002", "Priya Verma", "+91 00000 01002", True)):
        _add_order(c, "DEMO-ORD-1002-A", [outf[0]], ago(days=12))
        old = _add_cart(c, [mk[1]], ago(days=45), occasion="party")
        old.status = AbandonedCartStatus.RECOVERED.value
        old.recovered_at = ago(days=44)
        old.recovered_value_paise = old.total_paise
        _add_cart(c, [outf[1], acc[1]], ago(hours=72), occasion="festive")
        c.follow_ups.append(
            FollowUpHistory(
                message_text="[DEMO history] Seeded historical follow-up.",
                sent_at=ago(days=45),
                outcome=FollowUpOutcome.PURCHASED.value,
                outcome_at=ago(days=44),
            )
        )

    # 1003 Aman - price in cart snapshot is 15% LOWER than live price -> stale
    if c := add(_customer("DEMO-1003", "Aman Gupta", "+91 00000 01003", True)):
        _add_order(c, "DEMO-ORD-1003-A", [jew[1]], ago(days=20))
        _add_cart(c, [foot[1], mk[2]], ago(days=5), occasion="party", snapshot_factor=0.85)

    # 1004 Neha - one cart item is out of stock right now
    if c := add(_customer("DEMO-1004", "Neha Singh", "+91 00000 01004", True)):
        _add_order(c, "DEMO-ORD-1004-A", [acc[2]], ago(days=50))
        _add_cart(c, [oos, clu[1]], ago(days=4), occasion="reception")

    # 1005 Karan - opted out
    if c := add(_customer("DEMO-1005", "Karan Mehta", "+91 00000 01005", False)):
        _add_cart(c, [jew[2]], ago(days=3), occasion="wedding")

    # 1006 - missing name, no history, unknown preferences
    if c := add(_customer("DEMO-1006", None, "+91 00000 01006", True)):
        _add_cart(c, [clu[2]], ago(hours=50))

    # 1007 Vikram - inactive 95 days, no open cart
    if c := add(_customer("DEMO-1007", "Vikram Rao", "+91 00000 01007", True)):
        _add_order(c, "DEMO-ORD-1007-A", [outf[2]], ago(days=160))
        _add_order(c, "DEMO-ORD-1007-B", [foot[2], acc[3]], ago(days=95))

    # 1008 Sana - followed up 2 days ago already
    if c := add(_customer("DEMO-1008", "Sana Khan", "+91 00000 01008", True)):
        _add_order(c, "DEMO-ORD-1008-A", [mk[3]], ago(days=40))
        _add_cart(c, [jew[3]], ago(days=3), occasion="festive")
        c.follow_ups.append(
            FollowUpHistory(
                message_text="[DEMO history] Seeded follow-up sent two days ago.",
                sent_at=ago(days=2),
                outcome=FollowUpOutcome.NO_RESPONSE.value,
            )
        )

    # 1009 Rohit - open cart, but ordered the same product after abandoning
    if c := add(_customer("DEMO-1009", "Rohit Das", "+91 00000 01009", True)):
        _add_cart(c, [jew[4]], ago(days=4), occasion="wedding")
        _add_order(c, "DEMO-ORD-1009-A", [jew[4]], ago(days=1))

    # 1010 Divya - consented but no phone
    if c := add(_customer("DEMO-1010", "Divya Nair", None, True, email="divya.demo@example.invalid")):
        _add_cart(c, [clu[3]], ago(days=3), occasion="party")

    # 1011 Arjun - cart only 3 hours old
    if c := add(_customer("DEMO-1011", "Arjun Patel", "+91 00000 01011", True)):
        _add_cart(c, [jew[5]], ago(hours=3), occasion="wedding")

    db.commit()
    return len(created)


def main() -> None:
    if SessionLocal is None:
        raise SystemExit("DATABASE_URL is not configured.")
    db = SessionLocal()
    try:
        if "--reset" in sys.argv:
            reset(db)
        n = seed(db)
        print(f"Seeded {n} new synthetic customers (skipped any that already existed).")
    finally:
        db.close()


if __name__ == "__main__":
    main()