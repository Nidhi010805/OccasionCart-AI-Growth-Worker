"""AI Growth Worker ORM models (additive; no existing table is modified).

Status columns are plain strings backed by Python enums, so adding a state
later never needs an ALTER TYPE migration. All customers are SYNTHETIC.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class GrowthGoal(str, Enum):
    RECOVER_ABANDONED_CARTS = "RECOVER_ABANDONED_CARTS"
    INCREASE_REPEAT_PURCHASES = "INCREASE_REPEAT_PURCHASES"


class AbandonedCartStatus(str, Enum):
    OPEN = "OPEN"
    RECOVERED = "RECOVERED"
    EXPIRED = "EXPIRED"


class FollowUpOutcome(str, Enum):
    NO_RESPONSE = "NO_RESPONSE"
    REPLIED = "REPLIED"
    PURCHASED = "PURCHASED"
    OPTED_OUT = "OPTED_OUT"
    UNKNOWN = "UNKNOWN"


class RunStatus(str, Enum):
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class TaskStatus(str, Enum):
    PROPOSED = "PROPOSED"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    APPROVED = "APPROVED"
    SENDING = "SENDING"
    RETRYING = "RETRYING"
    SENT = "SENT"
    FAILED = "FAILED"
    REJECTED = "REJECTED"
    STALE = "STALE"
    SKIPPED = "SKIPPED"


class TaskOutcome(str, Enum):
    """What happened AFTER a follow-up was sent (measured, never guessed).

    CONVERTED    customer bought (cart items for RECOVER, anything for REPEAT)
                 inside the attribution window after the message.
    NO_CONVERSION window closed without a qualifying purchase.
    OPTED_OUT    customer opted out after the message.
    """

    CONVERTED = "CONVERTED"
    NO_CONVERSION = "NO_CONVERSION"
    OPTED_OUT = "OPTED_OUT"


class MessageStatus(str, Enum):
    SENT = "SENT"
    FAILED = "FAILED"


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    external_ref: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    # nullable ON PURPOSE: the worker must cope with missing info.
    name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # True = opted in, False = opted out, None = unknown (treated as NOT allowed).
    messaging_consent: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )

    orders: Mapped[list["CustomerOrder"]] = relationship(
        "CustomerOrder", back_populates="customer", cascade="all, delete-orphan"
    )
    abandoned_carts: Mapped[list["AbandonedCart"]] = relationship(
        "AbandonedCart", back_populates="customer", cascade="all, delete-orphan"
    )
    follow_ups: Mapped[list["FollowUpHistory"]] = relationship(
        "FollowUpHistory", back_populates="customer", cascade="all, delete-orphan"
    )


class CustomerOrder(Base):
    """Past purchase. `items` = JSON list of
    {product_id, sku, name, category, quantity, unit_price_paise}."""

    __tablename__ = "customer_orders"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    customer_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    order_ref: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    total_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    items: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    ordered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )

    customer: Mapped["Customer"] = relationship("Customer", back_populates="orders")


class AbandonedCart(Base):
    __tablename__ = "abandoned_carts"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    customer_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default=AbandonedCartStatus.OPEN.value, index=True
    )
    # Total when abandoned; compared against live prices to detect stale info.
    total_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    occasion: Mapped[str | None] = mapped_column(String(100), nullable=True)
    abandoned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )
    recovered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    recovered_value_paise: Mapped[int | None] = mapped_column(Integer, nullable=True)

    customer: Mapped["Customer"] = relationship("Customer", back_populates="abandoned_carts")
    items: Mapped[list["AbandonedCartItem"]] = relationship(
        "AbandonedCartItem",
        back_populates="cart",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class AbandonedCartItem(Base):
    __tablename__ = "abandoned_cart_items"
    __table_args__ = (
        UniqueConstraint("abandoned_cart_id", "product_id", name="uq_abandoned_cart_product"),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    abandoned_cart_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("abandoned_carts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("products.id"), nullable=False, index=True
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    unit_price_paise: Mapped[int] = mapped_column(Integer, nullable=False)  # snapshot

    cart: Mapped["AbandonedCart"] = relationship("AbandonedCart", back_populates="items")
    product = relationship("Product", lazy="joined")


class FollowUpHistory(Base):
    """Past follow-ups (seeded) plus every follow-up the worker sends."""

    __tablename__ = "follow_up_history"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    customer_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    abandoned_cart_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("abandoned_carts.id", ondelete="SET NULL"),
        nullable=True,
    )
    channel: Mapped[str] = mapped_column(String(24), nullable=False, default="WHATSAPP_SIM")
    message_text: Mapped[str] = mapped_column(Text, nullable=False)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    outcome: Mapped[str] = mapped_column(
        String(16), nullable=False, default=FollowUpOutcome.UNKNOWN.value
    )
    outcome_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    customer: Mapped["Customer"] = relationship("Customer", back_populates="follow_ups")


class WorkerRun(Base):
    __tablename__ = "worker_runs"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    goal: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default=RunStatus.RUNNING.value, index=True
    )
    # Model id that produced messages, or "FALLBACK_TEMPLATE".
    llm_mode: Mapped[str] = mapped_column(String(80), nullable=False, default="UNSET")
    params: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    summary: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, onupdate=_now
    )
    paused_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    tasks: Mapped[list["WorkerTask"]] = relationship(
        "WorkerTask", back_populates="run", cascade="all, delete-orphan"
    )


class WorkerTask(Base):
    __tablename__ = "worker_tasks"
    __table_args__ = (UniqueConstraint("run_id", "task_key", name="uq_worker_task_key"),)

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    run_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("worker_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    customer_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("customers.id"), nullable=False, index=True
    )
    abandoned_cart_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("abandoned_carts.id"), nullable=True
    )
    task_key: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default=TaskStatus.PROPOSED.value, index=True
    )

    eligibility: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    context_snapshot: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    recommendation: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    message_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    original_message_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    generated_by: Mapped[str | None] = mapped_column(String(80), nullable=True)
    generation_latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)

    cart_value_paise: Mapped[int | None] = mapped_column(Integer, nullable=True)
    price_snapshot: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    next_retry_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    decided_by: Mapped[str | None] = mapped_column(String(80), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # --- measured result (filled by services/growth/outcomes.py) ---------
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # None = not measured yet; see TaskOutcome.
    outcome: Mapped[str | None] = mapped_column(String(24), nullable=True, index=True)
    outcome_value_paise: Mapped[int | None] = mapped_column(Integer, nullable=True)
    outcome_order_ref: Mapped[str | None] = mapped_column(String(40), nullable=True)
    outcome_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, onupdate=_now
    )

    run: Mapped["WorkerRun"] = relationship("WorkerRun", back_populates="tasks")
    customer: Mapped["Customer"] = relationship("Customer")
    abandoned_cart: Mapped["AbandonedCart | None"] = relationship("AbandonedCart")


class OutboundMessage(Base):
    """Simulated outbound message. UNIQUE idempotency key = DB-level duplicate guard."""

    __tablename__ = "outbound_messages"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    task_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("worker_tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    customer_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("customers.id"), nullable=False, index=True
    )
    recipient_id: Mapped[str] = mapped_column(String(64), nullable=False)
    channel: Mapped[str] = mapped_column(String(24), nullable=False, default="WHATSAPP_SIM")
    body: Mapped[str] = mapped_column(Text, nullable=False)
    idempotency_key: Mapped[str] = mapped_column(
        String(128), unique=True, index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(12), nullable=False, index=True)
    attempt: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    provider_message_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now
    )


class WorkerEvent(Base):
    """Append-only execution log AND merchant approval/rejection audit trail."""

    __tablename__ = "worker_events"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    run_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("worker_runs.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    task_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("worker_tasks.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    event_type: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    level: Mapped[str] = mapped_column(String(8), nullable=False, default="INFO")
    actor: Mapped[str] = mapped_column(String(80), nullable=False, default="worker")
    message: Mapped[str | None] = mapped_column(String(500), nullable=True)
    data: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, index=True
    )


class CustomerMemory(Base):
    """Facts learned from past executions. Derived only from recorded events."""

    __tablename__ = "customer_memory"
    __table_args__ = (UniqueConstraint("customer_id", "key", name="uq_customer_memory_key"),)

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    customer_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    key: Mapped[str] = mapped_column(String(64), nullable=False)
    value: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    source_task_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_now, onupdate=_now
    )