from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4

from sqlalchemy import DateTime, Enum as SAEnum, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class SessionStatus(str, Enum):
    CREATED = "CREATED"
    PLANNING = "PLANNING"
    CART_READY = "CART_READY"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    APPROVED = "APPROVED"
    CHECKOUT = "CHECKOUT"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class ShoppingSession(Base):
    __tablename__ = "shopping_sessions"

    id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    raw_user_prompt: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    budget_paise: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    occasion: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )

    event_time: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    style_preferences: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )

    priority_categories: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )

    existing_outfit_type: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    existing_outfit_color: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    outfit_image_url: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    status: Mapped[SessionStatus] = mapped_column(
        SAEnum(
            SessionStatus,
            name="shopping_session_status",
        ),
        nullable=False,
        default=SessionStatus.CREATED,
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )