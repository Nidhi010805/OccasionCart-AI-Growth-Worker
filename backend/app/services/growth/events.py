"""Append-only execution log for the Growth Worker.

Every decision, retry, approval and send is written here so behaviour can be
verified afterwards (traces) and reconstructed after a restart.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.models.growth import WorkerEvent

# Event type names (strings, so new ones never need a migration).
RUN_STARTED = "RUN_STARTED"
RUN_PAUSED = "RUN_PAUSED"
RUN_RESUMED = "RUN_RESUMED"
RUN_COMPLETED = "RUN_COMPLETED"
RUN_RECOVERED = "RUN_RECOVERED"
CANDIDATE_EVALUATED = "CANDIDATE_EVALUATED"
TASK_CREATED = "TASK_CREATED"
TASK_SKIPPED = "TASK_SKIPPED"
MESSAGE_DRAFTED = "MESSAGE_DRAFTED"
APPROVAL_REQUESTED = "APPROVAL_REQUESTED"
TASK_APPROVED = "TASK_APPROVED"
TASK_REJECTED = "TASK_REJECTED"
MESSAGE_EDITED = "MESSAGE_EDITED"
SEND_ATTEMPTED = "SEND_ATTEMPTED"
SEND_SUCCEEDED = "SEND_SUCCEEDED"
SEND_FAILED = "SEND_FAILED"
SEND_RETRY_SCHEDULED = "SEND_RETRY_SCHEDULED"
SEND_DEDUPLICATED = "SEND_DEDUPLICATED"
SEND_BLOCKED = "SEND_BLOCKED"
STALE_DETECTED = "STALE_DETECTED"
MEMORY_UPDATED = "MEMORY_UPDATED"


def log_event(
    db: Session,
    event_type: str,
    message: str,
    *,
    run_id: UUID | None = None,
    task_id: UUID | None = None,
    level: str = "INFO",
    actor: str = "worker",
    data: dict | None = None,
) -> WorkerEvent:
    ev = WorkerEvent(
        run_id=run_id,
        task_id=task_id,
        event_type=event_type,
        level=level,
        actor=actor,
        message=message[:500],
        data=data or {},
    )
    db.add(ev)
    db.flush()
    return ev