from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.approval import ApprovalStatus


class ApprovalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    session_id: UUID
    cart_id: UUID
    cart_version: int
    approved_amount_paise: int
    status: ApprovalStatus
    created_at: datetime
    invalidated_at: datetime | None
    used_at: datetime | None