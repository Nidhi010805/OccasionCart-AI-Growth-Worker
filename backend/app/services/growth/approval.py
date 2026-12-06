"""Merchant approval workflow.

Approval is the ONLY way a task becomes sendable: approve() is the one place
that sets status APPROVED together with decided_by / decided_at. The messaging
tool independently refuses tasks lacking that record, so a restart, a retry,
or a bug elsewhere cannot bypass it.

Every decision writes an audit event (actor, before/after for edits).
Row locks (SELECT ... FOR UPDATE) make double-clicks and concurrent decisions safe.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.growth import TaskStatus, WorkerTask
from app.services.growth import events, memory
from app.services.growth.guardrails import validate_message


class TaskNotFound(Exception):
    pass


class InvalidTransition(Exception):
    pass


class MessageValidationError(Exception):
    def __init__(self, violations: list[str]) -> None:
        self.violations = violations
        super().__init__("Message rejected by guardrails: " + ", ".join(violations))


@dataclass
class DecisionResult:
    task_id: UUID
    ok: bool
    status: str | None = None
    error: str | None = None
    violations: list[str] | None = None


def _lock(db: Session, task_id: UUID) -> WorkerTask:
    task = db.scalars(
        select(WorkerTask).where(WorkerTask.id == task_id).with_for_update()
    ).first()
    if task is None:
        raise TaskNotFound(str(task_id))
    return task


def _apply_edit(db: Session, task: WorkerTask, new_text: str, actor: str) -> None:
    violations = validate_message(new_text, task.context_snapshot)
    if violations:
        events.log_event(
            db,
            events.MESSAGE_EDITED,
            f"Edit rejected by guardrails: {', '.join(violations)}.",
            run_id=task.run_id,
            task_id=task.id,
            level="WARN",
            actor=actor,
            data={"violations": violations, "attempted_text": new_text},
        )
        raise MessageValidationError(violations)
    before = task.message_text
    task.message_text = new_text.strip()
    events.log_event(
        db,
        events.MESSAGE_EDITED,
        "Merchant edited the message before approval.",
        run_id=task.run_id,
        task_id=task.id,
        actor=actor,
        data={"before": before, "after": task.message_text},
    )


def edit_message(db: Session, task_id: UUID, actor: str, new_text: str) -> WorkerTask:
    """Edit without approving. The task stays AWAITING_APPROVAL."""
    task = _lock(db, task_id)
    if task.status != TaskStatus.AWAITING_APPROVAL.value:
        raise InvalidTransition(f"Cannot edit a task that is {task.status}.")
    try:
        _apply_edit(db, task, new_text, actor)
    except MessageValidationError:
        db.commit()  # keep the audit record of the rejected edit
        raise
    db.commit()
    return task


def approve(
    db: Session, task_id: UUID, actor: str, edited_text: str | None = None
) -> WorkerTask:
    task = _lock(db, task_id)
    if task.status != TaskStatus.AWAITING_APPROVAL.value:
        raise InvalidTransition(f"Only AWAITING_APPROVAL tasks can be approved (is {task.status}).")
    if edited_text is not None and edited_text.strip() != (task.message_text or "").strip():
        try:
            _apply_edit(db, task, edited_text, actor)
        except MessageValidationError:
            db.commit()
            raise
    # Final guard on whatever text will actually be sent.
    violations = validate_message(task.message_text, task.context_snapshot)
    if violations:
        db.commit()
        raise MessageValidationError(violations)

    task.status = TaskStatus.APPROVED.value
    task.decided_by = actor
    task.decided_at = datetime.now(timezone.utc)
    events.log_event(
        db,
        events.TASK_APPROVED,
        f"Merchant approved message for {task.customer.external_ref}.",
        run_id=task.run_id,
        task_id=task.id,
        actor=actor,
        data={
            "message": task.message_text,
            "edited": task.message_text != task.original_message_text,
        },
    )
    db.commit()
    return task


def reject(db: Session, task_id: UUID, actor: str, reason: str | None = None) -> WorkerTask:
    task = _lock(db, task_id)
    if task.status not in (TaskStatus.AWAITING_APPROVAL.value, TaskStatus.APPROVED.value):
        raise InvalidTransition(f"Cannot reject a task that is {task.status}.")
    task.status = TaskStatus.REJECTED.value
    task.decided_by = actor
    task.decided_at = datetime.now(timezone.utc)
    task.last_error = None
    events.log_event(
        db,
        events.TASK_REJECTED,
        f"Merchant rejected message for {task.customer.external_ref}.",
        run_id=task.run_id,
        task_id=task.id,
        actor=actor,
        data={"reason": reason, "message": task.message_text},
    )
    memory.remember(
        db,
        task.customer_id,
        "last_rejection",
        {"at": task.decided_at.isoformat(), "reason": reason},
        source_task_id=task.id,
    )
    db.commit()
    return task


def _bulk(db: Session, task_ids: list[UUID], fn) -> list[DecisionResult]:
    results: list[DecisionResult] = []
    for tid in task_ids:
        try:
            task = fn(tid)
            results.append(DecisionResult(tid, True, status=task.status))
        except TaskNotFound:
            results.append(DecisionResult(tid, False, error="TASK_NOT_FOUND"))
        except InvalidTransition as e:
            results.append(DecisionResult(tid, False, error=str(e)))
        except MessageValidationError as e:
            results.append(DecisionResult(tid, False, error="VALIDATION", violations=e.violations))
    return results


def approve_many(db: Session, task_ids: list[UUID], actor: str) -> list[DecisionResult]:
    return _bulk(db, task_ids, lambda tid: approve(db, tid, actor))


def reject_many(
    db: Session, task_ids: list[UUID], actor: str, reason: str | None = None
) -> list[DecisionResult]:
    return _bulk(db, task_ids, lambda tid: reject(db, tid, actor, reason))