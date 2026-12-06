"""SYNTHETIC world changes for demos, adverse-scenario tests and evaluation.

Everything here mutates demo data only (customers with is_synthetic=True,
order refs starting "SIM-"). Nothing here is reachable outside
APP_ENV=development through the API.
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.growth import (
    AbandonedCart,
    AbandonedCartStatus,
    Customer,
    CustomerOrder,
    FollowUpHistory,
    FollowUpOutcome,
    WorkerEvent,
)
from app.models.product import Product
from app.services.growth import events


class NotSyntheticError(Exception):
    pass


def _customer(db: Session, ref: str) -> Customer:
    c = db.scalars(select(Customer).where(Customer.external_ref == ref)).first()
    if c is None:
        raise LookupError(f"Customer {ref} not found")
    if not c.is_synthetic:
        raise NotSyntheticError(f"{ref} is not a synthetic customer")
    return c


def purchase_cart(db: Session, ref: str, *, at: datetime | None = None) -> CustomerOrder:
    """The customer buys what is in their latest open cart (at LIVE prices)."""
    c = _customer(db, ref)
    carts = [k for k in c.abandoned_carts if k.status == AbandonedCartStatus.OPEN.value]
    if not carts:
        raise LookupError(f"{ref} has no open cart")
    cart: AbandonedCart = max(carts, key=lambda k: k.abandoned_at)
    items = [
        {
            "product_id": str(i.product_id),
            "sku": i.product.sku,
            "name": i.product.name,
            "category": i.product.category.value,
            "quantity": i.quantity,
            "unit_price_paise": i.product.price_paise,
        }
        for i in cart.items
    ]
    return _order(db, c, items, at)


def purchase_products(
    db: Session, ref: str, skus: list[str], *, at: datetime | None = None
) -> CustomerOrder:
    c = _customer(db, ref)
    products = db.scalars(select(Product).where(Product.sku.in_(skus))).all()
    if not products:
        raise LookupError("No matching products")
    items = [
        {
            "product_id": str(p.id), "sku": p.sku, "name": p.name,
            "category": p.category.value, "quantity": 1, "unit_price_paise": p.price_paise,
        }
        for p in products
    ]
    return _order(db, c, items, at)


def _order(db: Session, c: Customer, items: list[dict], at: datetime | None) -> CustomerOrder:
    order = CustomerOrder(
        customer_id=c.id,
        order_ref=f"SIM-{uuid4().hex[:8].upper()}",
        total_paise=sum(i["unit_price_paise"] * i["quantity"] for i in items),
        items=items,
        ordered_at=at or datetime.now(timezone.utc),
    )
    db.add(order)
    events.log_event(
        db, "SIMULATION", f"[SIM] {c.external_ref} placed order {order.order_ref}.",
        actor="simulator", data={"order_ref": order.order_ref, "items": [i["sku"] for i in items]},
    )
    db.commit()
    db.refresh(c)
    return order


def change_price(db: Session, sku: str, new_price_paise: int) -> Product:
    p = db.scalars(select(Product).where(Product.sku == sku)).first()
    if p is None:
        raise LookupError(sku)
    old = p.price_paise
    p.price_paise = new_price_paise
    events.log_event(
        db, "SIMULATION", f"[SIM] Price of {sku} changed {old} -> {new_price_paise} paise.",
        actor="simulator",
        data={"sku": sku, "field": "price_paise", "old": old, "new": new_price_paise},
    )
    db.commit()
    return p


def set_stock(db: Session, sku: str, quantity: int) -> Product:
    p = db.scalars(select(Product).where(Product.sku == sku)).first()
    if p is None:
        raise LookupError(sku)
    old = p.stock_quantity
    p.stock_quantity = quantity
    events.log_event(
        db, "SIMULATION", f"[SIM] Stock of {sku} changed {old} -> {quantity}.",
        actor="simulator",
        data={"sku": sku, "field": "stock_quantity", "old": old, "new": quantity},
    )
    db.commit()
    return p


def opt_out(db: Session, ref: str) -> Customer:
    c = _customer(db, ref)
    c.messaging_consent = False
    db.add(FollowUpHistory(
        customer_id=c.id,
        message_text="[SIM] Customer replied STOP.",
        sent_at=datetime.now(timezone.utc),
        outcome=FollowUpOutcome.OPTED_OUT.value,
        outcome_at=datetime.now(timezone.utc),
    ))
    events.log_event(db, "SIMULATION", f"[SIM] {ref} opted out.", actor="simulator")
    db.commit()
    return c


def undo_product_changes(db: Session) -> int:
    """Restore every product price/stock changed through this module to its
    value before the FIRST simulated change, then clear those log entries."""
    evs = db.scalars(
        select(WorkerEvent)
        .where(WorkerEvent.event_type == "SIMULATION", WorkerEvent.actor == "simulator")
        .order_by(WorkerEvent.created_at)
    ).all()
    originals: dict[tuple[str, str], int] = {}
    for e in evs:
        d = e.data or {}
        if d.get("sku") and d.get("field"):
            originals.setdefault((d["sku"], d["field"]), d["old"])
    for (sku, fld), value in originals.items():
        p = db.scalars(select(Product).where(Product.sku == sku)).first()
        if p is not None:
            setattr(p, fld, value)
    for e in evs:
        db.delete(e)
    db.commit()
    return len(originals)
