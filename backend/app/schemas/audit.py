from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.audit_event import (
    AuditActorType,
    AuditEventType,
)


class AuditEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    session_id: UUID
    event_type: AuditEventType
    actor_type: AuditActorType
    message: str | None
    metadata_json: dict
    created_at: datetime


class AuditTrailResponse(BaseModel):
    session_id: UUID
    events: list[AuditEventRead]
    total: int