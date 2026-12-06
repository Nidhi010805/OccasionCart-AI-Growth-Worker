"""Merchant-facing audit routes."""

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.audit import AuditTrailResponse
from app.services.audit_service import (
    get_session_audit_events,
)


router = APIRouter(
    prefix="/merchant",
    tags=["Merchant"],
)


@router.get(
    "/sessions/{session_id}/audit",
    response_model=AuditTrailResponse,
    summary="Get audit trail for a shopping session",
)
def get_session_audit_trail(
    session_id: UUID,
    db: Session = Depends(get_db),
) -> AuditTrailResponse:
    events = get_session_audit_events(
        db,
        session_id,
    )

    return AuditTrailResponse(
        session_id=session_id,
        events=events,
        total=len(events),
    )