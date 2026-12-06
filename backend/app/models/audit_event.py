from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4

from sqlalchemy import (
    DateTime,
    ForeignKey,
    String,
)
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import (
    UUID as PGUUID,
)
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
)

from app.models.base import Base


class AuditActorType(str, Enum):
    USER = "USER"
    SYSTEM = "SYSTEM"
    AGENT = "AGENT"
    MERCHANT = "MERCHANT"
    PAYMENT_PROVIDER = "PAYMENT_PROVIDER"


class AuditEventType(str, Enum):
    SESSION_CREATED = "SESSION_CREATED"
    SESSION_UPDATED = "SESSION_UPDATED"

    INTENT_PARSED = "INTENT_PARSED"
    PLAN_CREATED = "PLAN_CREATED"

    CART_CREATED = "CART_CREATED"

    PRODUCT_ADDED = "PRODUCT_ADDED"
    PRODUCT_REMOVED = "PRODUCT_REMOVED"
    PRODUCT_REPLACED = "PRODUCT_REPLACED"

    BUDGET_VALIDATION_FAILED = (
        "BUDGET_VALIDATION_FAILED"
    )
    POLICY_VALIDATION_FAILED = (
        "POLICY_VALIDATION_FAILED"
    )

    APPROVAL_GRANTED = "APPROVAL_GRANTED"
    APPROVAL_INVALIDATED = "APPROVAL_INVALIDATED"
    APPROVAL_USED = "APPROVAL_USED"

    CHECKOUT_VALIDATED = "CHECKOUT_VALIDATED"
    CHECKOUT_BLOCKED = "CHECKOUT_BLOCKED"

    RAZORPAY_ORDER_CREATED = "RAZORPAY_ORDER_CREATED"

    PAYMENT_SUCCESS = "PAYMENT_SUCCESS"
    PAYMENT_FAILED = "PAYMENT_FAILED"

    RECOVERY_REQUIRED = "RECOVERY_REQUIRED"
    RECOVERY_CANDIDATES_GENERATED = (
        "RECOVERY_CANDIDATES_GENERATED"
    )
    RECOVERY_REPLACEMENT_APPLIED = (
        "RECOVERY_REPLACEMENT_APPLIED"
    )

    CROSS_SELL_OFFERED = "CROSS_SELL_OFFERED"
    CROSS_SELL_ACCEPTED = "CROSS_SELL_ACCEPTED"

    AGENT_QUOTE_AUTHORIZED = (
        "AGENT_QUOTE_AUTHORIZED"
    )


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    session_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey(
            "shopping_sessions.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    event_type: Mapped[AuditEventType] = (
        mapped_column(
            SAEnum(
                AuditEventType,
                name="audit_event_type",
            ),
            nullable=False,
            index=True,
        )
    )

    actor_type: Mapped[AuditActorType] = (
        mapped_column(
            SAEnum(
                AuditActorType,
                name="audit_actor_type",
            ),
            nullable=False,
            default=AuditActorType.SYSTEM,
            index=True,
        )
    )

    message: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    metadata_json: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(
            timezone.utc
        ),
        index=True,
    )