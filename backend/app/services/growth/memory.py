
"""Per-customer memory that persists between worker executions.

Memory only stores facts derived from RECORDED events (e.g. the outcome of a
follow-up the worker actually sent). It is never written from LLM guesses.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.growth import CustomerMemory


def remember(
    db: Session,
    customer_id: UUID,
    key: str,
    value: dict,
    *,
    source_task_id: UUID | None = None,
) -> CustomerMemory:
    row = db.scalars(
        select(CustomerMemory).where(
            CustomerMemory.customer_id == customer_id, CustomerMemory.key == key
        )
    ).first()
    if row is None:
        row = CustomerMemory(
            customer_id=customer_id, key=key, value=value, source_task_id=source_task_id
        )
        db.add(row)
    else:
        row.value = value
        row.source_task_id = source_task_id
    db.flush()
    return row


def recall_all(db: Session, customer_id: UUID) -> dict[str, dict]:
    rows = db.scalars(
        select(CustomerMemory).where(CustomerMemory.customer_id == customer_id)
    ).all()
    return {r.key: r.value for r in rows}
