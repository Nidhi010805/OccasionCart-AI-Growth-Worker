from __future__ import annotations

from collections.abc import Mapping
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit_event import (
    AuditActorType,
    AuditEvent,
    AuditEventType,
)


def log_event(
    db: Session,
    *,
    session_id: UUID,
    event_type: AuditEventType,
    actor_type: AuditActorType = AuditActorType.SYSTEM,
    message: str | None = None,
    metadata: dict | None = None,
    commit: bool = False,
) -> AuditEvent:
    event = AuditEvent(
        session_id=session_id,
        event_type=event_type,
        actor_type=actor_type,
        message=message,
        metadata_json=_to_json_compatible(metadata or {}),
    )

    db.add(event)

    if commit:
        db.commit()
        db.refresh(event)
    else:
        db.flush()

    return event


def _to_json_compatible(value, *, path: str = "metadata"):
    """Convert audit metadata to values accepted by PostgreSQL JSONB."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value

    if isinstance(value, (UUID, datetime, date)):
        return value.isoformat() if hasattr(value, "isoformat") else str(value)

    if isinstance(value, Enum):
        return _to_json_compatible(value.value, path=path)

    if isinstance(value, Decimal):
        return str(value)

    if isinstance(value, BaseModel):
        return _to_json_compatible(value.model_dump(mode="json"), path=path)

    if isinstance(value, Mapping):
        output = {}
        for key, item in value.items():
            if not isinstance(key, (str, int, float, bool)) and key is not None:
                if isinstance(key, UUID):
                    key = str(key)
                else:
                    raise TypeError(
                        f"{path} contains unsupported JSON object key type "
                        f"{type(key).__name__}."
                    )
            output[str(key) if key is not None else "null"] = (
                _to_json_compatible(item, path=f"{path}.{key}")
            )
        return output

    if isinstance(value, (list, tuple, set, frozenset)):
        return [
            _to_json_compatible(item, path=f"{path}[{index}]")
            for index, item in enumerate(value)
        ]

    if hasattr(value, "__table__"):
        raise TypeError(
            f"{path} contains an SQLAlchemy object "
            f"({type(value).__name__}); pass JSON-safe fields instead."
        )

    raise TypeError(
        f"{path} contains unsupported value type {type(value).__name__}."
    )


def get_session_audit_events(
    db: Session,
    session_id: UUID,
) -> list[AuditEvent]:
    statement = (
        select(AuditEvent)
        .where(
            AuditEvent.session_id == session_id
        )
        .order_by(
            AuditEvent.created_at.asc()
        )
    )

    return list(
        db.scalars(statement).all()
    )