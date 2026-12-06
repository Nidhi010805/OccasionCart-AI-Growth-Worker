"""SIMULATED WhatsApp/SMS-style messaging tool.

No real provider is called. Nothing leaves this process: "sending" means
writing an OutboundMessage row with is_simulated=True.

Guarantees:
  * Only APPROVED tasks can be sent (NotApprovedError otherwise).
  * One message per task: the idempotency key is derived from the task id and
    is UNIQUE in the database, so a second call can never create a second
    message, even under concurrency.
  * Consent and phone are re-checked at send time (defence in depth).
  * Failures can be injected (by rate, or deterministically per recipient)
    so retry handling can be tested. Injected failures are transient.

The tool flushes but never commits; the caller owns the transaction so that
"message sent" and "task marked SENT" succeed or fail together.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.growth import MessageStatus, OutboundMessage, TaskStatus, WorkerTask
from app.services.growth import events

SENDABLE_STATUSES = (
    TaskStatus.APPROVED.value,
    TaskStatus.SENDING.value,
    TaskStatus.RETRYING.value,
)


class NotApprovedError(Exception):
    """Raised when asked to send a task that has no merchant approval."""


@dataclass
class SendResult:
    ok: bool
    deduplicated: bool = False
    transient: bool = False  # True -> worth retrying
    message_id: str | None = None
    error: str | None = None


def idempotency_key(task: WorkerTask) -> str:
    return f"task:{task.id}:send"


class SimulatedMessagingTool:
    def __init__(
        self,
        failure_rate: float | None = None,
        fail_first: dict[str, int] | None = None,
        rng: random.Random | None = None,
    ) -> None:
        """
        failure_rate: chance (0..1) any send fails. Defaults to the
            GROWTH_SIM_FAILURE_RATE setting.
        fail_first: {customer_ref: n} -> the first n attempts for that
            customer fail. Deterministic, for tests and demos.
        """
        self.failure_rate = (
            get_settings().growth_sim_failure_rate if failure_rate is None else failure_rate
        )
        self.fail_first = dict(fail_first or {})
        self._rng = rng or random.Random()

    # ------------------------------------------------------------------
    def send(self, db: Session, task: WorkerTask) -> SendResult:
        customer = task.customer
        key = idempotency_key(task)

        # 1. Approval gate. Checked here, not just in the caller.
        if (
            task.status not in SENDABLE_STATUSES
            or task.decided_at is None
            or not task.decided_by
        ):
            events.log_event(
                db,
                events.SEND_BLOCKED,
                f"Refused to send task {task.id}: not approved by a merchant.",
                run_id=task.run_id,
                task_id=task.id,
                level="ERROR",
                data={"status": task.status},
            )
            raise NotApprovedError(f"Task {task.id} is {task.status}; approval is required.")

        body = (task.message_text or "").strip()
        if not body:
            return self._permanent(db, task, "EMPTY_MESSAGE", "Message body is empty.")

        # 2. Idempotency: already delivered -> do nothing.
        existing = db.scalars(
            select(OutboundMessage).where(OutboundMessage.idempotency_key == key)
        ).first()
        if existing is not None and existing.status == MessageStatus.SENT.value:
            events.log_event(
                db,
                events.SEND_DEDUPLICATED,
                f"Duplicate send suppressed for task {task.id}.",
                run_id=task.run_id,
                task_id=task.id,
                level="WARN",
                data={"idempotency_key": key, "message_id": existing.provider_message_id},
            )
            return SendResult(ok=True, deduplicated=True, message_id=existing.provider_message_id)

        # 3. Re-check consent and contact at send time.
        if customer.messaging_consent is not True:
            return self._permanent(db, task, "NO_CONSENT", "Customer consent is not on record.")
        if not customer.phone:
            return self._permanent(db, task, "MISSING_RECIPIENT", "No phone number on file.")

        attempt = (existing.attempt + 1) if existing is not None else 1
        events.log_event(
            db,
            events.SEND_ATTEMPTED,
            f"Sending (simulated) to {customer.external_ref}, attempt {attempt}.",
            run_id=task.run_id,
            task_id=task.id,
            data={"attempt": attempt, "idempotency_key": key},
        )

        # 4. Failure injection (transient by definition).
        if self._should_fail(customer.external_ref, attempt):
            err = "SIM_TEMPORARY_FAILURE: simulated provider timeout"
            self._record(db, task, key, existing, MessageStatus.FAILED, attempt, None, err)
            events.log_event(
                db,
                events.SEND_FAILED,
                f"Simulated send failed (attempt {attempt}).",
                run_id=task.run_id,
                task_id=task.id,
                level="WARN",
                data={"attempt": attempt, "error": err, "transient": True},
            )
            return SendResult(ok=False, transient=True, error=err)

        # 5. "Deliver". The unique key is the last line of defence against a
        #    concurrent duplicate: the loser's insert violates it.
        provider_id = f"SIM-{uuid4().hex[:12]}"
        try:
            with db.begin_nested():
                self._record(
                    db, task, key, existing, MessageStatus.SENT, attempt, provider_id, None
                )
        except IntegrityError:
            events.log_event(
                db,
                events.SEND_DEDUPLICATED,
                f"Concurrent duplicate blocked by unique key for task {task.id}.",
                run_id=task.run_id,
                task_id=task.id,
                level="WARN",
                data={"idempotency_key": key},
            )
            return SendResult(ok=True, deduplicated=True)

        events.log_event(
            db,
            events.SEND_SUCCEEDED,
            f"Simulated message delivered to {customer.external_ref}.",
            run_id=task.run_id,
            task_id=task.id,
            data={"attempt": attempt, "message_id": provider_id, "simulated": True},
        )
        return SendResult(ok=True, message_id=provider_id)

    # ------------------------------------------------------------------
    def _should_fail(self, ref: str, attempt: int) -> bool:
        remaining = self.fail_first.get(ref, 0)
        if remaining > 0:
            self.fail_first[ref] = remaining - 1
            return True
        return self.failure_rate > 0 and self._rng.random() < self.failure_rate

    def _permanent(self, db: Session, task: WorkerTask, code: str, msg: str) -> SendResult:
        events.log_event(
            db,
            events.SEND_BLOCKED,
            f"Send blocked for task {task.id}: {code}.",
            run_id=task.run_id,
            task_id=task.id,
            level="ERROR",
            data={"code": code, "detail": msg},
        )
        return SendResult(ok=False, transient=False, error=f"{code}: {msg}")

    def _record(
        self,
        db: Session,
        task: WorkerTask,
        key: str,
        existing: OutboundMessage | None,
        status: MessageStatus,
        attempt: int,
        provider_id: str | None,
        error: str | None,
    ) -> OutboundMessage:
        if existing is None:
            row = OutboundMessage(
                task_id=task.id,
                customer_id=task.customer_id,
                recipient_id=task.customer.external_ref,
                body=task.message_text,
                idempotency_key=key,
                status=status.value,
                attempt=attempt,
                provider_message_id=provider_id,
                error=error,
                is_simulated=True,
            )
            db.add(row)
        else:
            row = existing
            row.status = status.value
            row.attempt = attempt
            row.provider_message_id = provider_id
            row.error = error
            row.body = task.message_text
            row.created_at = datetime.now(timezone.utc)
        db.flush()
        return row