"""Shared helpers for growth worker tests."""

import uuid
from datetime import datetime, timezone

from app.models.growth import TaskStatus, WorkerRun, WorkerTask
from app.models.product import Product, ProductCategory


def make_catalog(db) -> None:
    """Minimal catalog: 8 healthy products per category + one out-of-stock."""
    for cat in (
        ProductCategory.JEWELLERY,
        ProductCategory.CLUTCH,
        ProductCategory.FOOTWEAR,
        ProductCategory.MAKEUP,
        ProductCategory.ACCESSORY,
        ProductCategory.OUTFIT,
    ):
        for i in range(8):
            db.add(
                Product(
                    sku=f"T-{cat.value[:3]}-{uuid.uuid4().hex[:6]}",
                    name=f"Test {cat.value.title()} {i}",
                    category=cat,
                    price_paise=100000 + i * 1000,
                    currency="INR",
                    stock_quantity=20,
                    is_active=True,
                )
            )
    db.add(
        Product(
            sku=f"T-OOS-{uuid.uuid4().hex[:6]}",
            name="Test Out Of Stock",
            category=ProductCategory.CLUTCH,
            price_paise=90000,
            currency="INR",
            stock_quantity=0,
            is_active=True,
        )
    )
    db.flush()


def make_task(
    db,
    customer,
    cart=None,
    status: str = TaskStatus.APPROVED.value,
    approved: bool = True,
    message: str = "Hi! Your items are still available.",
    run: WorkerRun | None = None,
) -> WorkerTask:
    if run is None:
        run = WorkerRun(goal="RECOVER_ABANDONED_CARTS", llm_mode="FALLBACK_TEMPLATE")
        db.add(run)
        db.flush()
    task = WorkerTask(
        run_id=run.id,
        customer_id=customer.id,
        abandoned_cart_id=cart.id if cart else None,
        task_key=f"{customer.id}:{cart.id if cart else 'none'}",
        status=status,
        message_text=message,
        original_message_text=message,
        decided_by="merchant:test" if approved else None,
        decided_at=datetime.now(timezone.utc) if approved else None,
    )
    db.add(task)
    db.flush()
    return task