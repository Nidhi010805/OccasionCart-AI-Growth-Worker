from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.shopping_session import (
    ShoppingSession,
    SessionStatus,
)
from app.schemas.shopping_session import (
    ShoppingSessionCreate,
    ShoppingSessionUpdate,
)
from app.models.audit_event import (
    AuditActorType,
    AuditEventType,
)
from app.services.audit_service import log_event


def create_session(
    db: Session,
    data: ShoppingSessionCreate,
    *,
    actor_type: AuditActorType = AuditActorType.USER,
) -> ShoppingSession:
    session = ShoppingSession(
        raw_user_prompt=data.raw_user_prompt,
        budget_paise=data.budget_paise,
        occasion=data.occasion,
        event_time=data.event_time,
        style_preferences=data.style_preferences,
        priority_categories=data.priority_categories,
        existing_outfit_type=data.existing_outfit_type,
        existing_outfit_color=data.existing_outfit_color,
        outfit_image_url=data.outfit_image_url,
        status=SessionStatus.CREATED,
    )

    db.add(session)
    db.flush()

    log_event(
        db,
        session_id=session.id,
        event_type=AuditEventType.SESSION_CREATED,
        actor_type=actor_type,
        message="Shopping session created.",
        metadata={
            "budget_paise": session.budget_paise,
            "occasion": session.occasion,
            "priority_categories": (
                session.priority_categories
            ),
        },
        commit=False,
    )

    db.commit()
    db.refresh(session)

    return session


def get_session_by_id(
    db: Session,
    session_id: UUID,
) -> ShoppingSession | None:
    statement = select(
        ShoppingSession
    ).where(
        ShoppingSession.id == session_id
    )

    return db.scalar(statement)


def update_session(
    db: Session,
    session: ShoppingSession,
    data: ShoppingSessionUpdate,
) -> ShoppingSession:
    update_data = data.model_dump(
        exclude_unset=True,
    )

    previous_values = {
        field: getattr(
            session,
            field,
        )
        for field in update_data
    }

    for field, value in update_data.items():
        setattr(
            session,
            field,
            value,
        )

    log_event(
        db,
        session_id=session.id,
        event_type=AuditEventType.SESSION_UPDATED,
        actor_type=AuditActorType.USER,
        message="Shopping session context updated.",
        metadata={
            "changed_fields": list(
                update_data.keys()
            ),
            "previous_values": previous_values,
            "new_values": update_data,
        },
        commit=False,
    )

    db.add(session)
    db.commit()
    db.refresh(session)

    return session


def set_session_status(
    db: Session,
    session: ShoppingSession,
    status: SessionStatus,
) -> ShoppingSession:
    """
    Internal helper for future phases.

    Cart, approval and checkout services will use
    this method instead of allowing the frontend
    to freely change status.
    """

    session.status = status

    db.add(session)
    db.commit()
    db.refresh(session)

    return session