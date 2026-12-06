"""The Growth Worker: a single, reliable, DB-backed state machine.

Design rules
------------
* ALL state lives in Postgres (runs, tasks, messages, events). Nothing the
  worker needs to resume is held in memory, so a restart loses nothing.
* Decisions (eligibility, freshness, stock, price, consent, duplicates,
  approval) are deterministic code. The generator (LLM or template) only
  writes text and an explanation.
* Nothing is sent without a merchant approval record. `execute_approved` only
  looks at APPROVED/RETRYING tasks, and the messaging tool re-checks approval.
* Sends are idempotent (unique key per task), so retrying or re-running after
  a crash can never produce a second message.

Task states:
  AWAITING_APPROVAL -> APPROVED -> SENDING -> SENT
                          |            |-> RETRYING -> SENDING ... -> FAILED
                          |-> STALE (price/stock/cart changed before send)
  AWAITING_APPROVAL/APPROVED -> REJECTED
  (ineligible customers are recorded as SKIPPED with the reasons)
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.models.growth import (
    AbandonedCartStatus,
    FollowUpHistory,
    FollowUpOutcome,
    GrowthGoal,
    RunStatus,
    TaskStatus,
    WorkerRun,
    WorkerTask,
)
from app.services.growth import eligibility, events, memory
from app.services.growth.context import build_context
from app.services.growth.generator import MessageGenerator, TemplateGenerator
from app.services.growth.guardrails import validate_message
from app.services.growth.messaging_tool import NotApprovedError, SimulatedMessagingTool

IN_FLIGHT = (
    TaskStatus.AWAITING_APPROVAL.value,
    TaskStatus.APPROVED.value,
    TaskStatus.SENDING.value,
    TaskStatus.RETRYING.value,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


class GrowthWorker:
    def __init__(
        self,
        generator: MessageGenerator | None = None,
        tool: SimulatedMessagingTool | None = None,
        *,
        retry_base_seconds: int = 30,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.generator = generator or TemplateGenerator()
        self.tool = tool or SimulatedMessagingTool()
        self.retry_base_seconds = retry_base_seconds

    # ------------------------------------------------------------------ runs
    def start_run(
        self, db: Session, goal: str, *, actor: str = "merchant", generator_mode: str | None = None
    ) -> WorkerRun:
        if goal not in {g.value for g in GrowthGoal}:
            raise ValueError(f"Unknown goal: {goal}")
        run = WorkerRun(
            goal=goal,
            status=RunStatus.RUNNING.value,
            llm_mode=self.generator.name,
            params={"actor": actor, "generator_mode": generator_mode},
        )
        db.add(run)
        db.flush()
        events.log_event(
            db,
            events.RUN_STARTED,
            f"Run started for goal {goal} (message mode: {self.generator.name}).",
            run_id=run.id,
            actor=actor,
            data={"goal": goal, "llm_mode": self.generator.name},
        )
        db.commit()
        self.process_run(db, run.id)
        return db.get(WorkerRun, run.id)

    def process_run(self, db: Session, run_id: UUID) -> WorkerRun:
        """Evaluate candidates and draft messages. Idempotent and resumable:
        candidates that already have a task in this run are skipped, and each
        task is committed on its own, so progress survives a crash."""
        run = db.get(WorkerRun, run_id)
        if run is None:
            raise LookupError(str(run_id))
        if run.status in (RunStatus.PAUSED.value, RunStatus.FAILED.value):
            return run

        for customer, cart in eligibility.find_candidates(db, run.goal):
            db.refresh(run)
            if run.status == RunStatus.PAUSED.value:
                return run  # stop cleanly; resume() continues from here

            key = f"{run.goal}:{customer.id}:{cart.id if cart else 'none'}"
            exists = db.scalars(
                select(WorkerTask.id).where(WorkerTask.run_id == run.id, WorkerTask.task_key == key)
            ).first()
            if exists:
                continue
            try:
                self._draft_task(db, run, customer, cart, key)
                db.commit()
            except IntegrityError:
                db.rollback()  # another worker created it first: fine
                db.expire_all()

        run = db.get(WorkerRun, run_id)
        self._refresh_run_status(db, run)
        db.commit()
        return run

    def _draft_task(self, db: Session, run: WorkerRun, customer, cart, key: str) -> None:
        result = eligibility.evaluate(db, customer, cart, run.goal)
        base = dict(
            run_id=run.id,
            customer_id=customer.id,
            abandoned_cart_id=cart.id if cart else None,
            task_key=key,
            eligibility=result.to_dict(),
            max_attempts=self.settings.growth_max_attempts,
        )
        events.log_event(
            db,
            events.CANDIDATE_EVALUATED,
            f"{customer.external_ref}: {result.code}",
            run_id=run.id,
            data={"customer": customer.external_ref, "eligible": result.eligible, "code": result.code},
        )

        if not result.eligible:
            reasons = "; ".join(c.detail for c in result.failed)
            task = WorkerTask(**base, status=TaskStatus.SKIPPED.value, reason=reasons)
            db.add(task)
            db.flush()
            events.log_event(
                db,
                events.TASK_SKIPPED,
                f"{customer.external_ref} skipped: {result.code}.",
                run_id=run.id,
                task_id=task.id,
                data={"code": result.code},
            )
            return

        ctx = build_context(db, customer, cart)
        if ctx["contradictions"]:
            codes = [c["code"] for c in ctx["contradictions"]]
            task = WorkerTask(
                **{**base, "eligibility": {**base["eligibility"], "eligible": False,
                                           "code": "CONTRADICTORY_DATA"}},
                status=TaskStatus.SKIPPED.value,
                reason="Contradictory data: " + "; ".join(c["detail"] for c in ctx["contradictions"]),
                context_snapshot=ctx,
            )
            db.add(task)
            db.flush()
            events.log_event(
                db, events.TASK_SKIPPED, f"{customer.external_ref} skipped: contradictory data.",
                run_id=run.id, task_id=task.id, level="WARN", data={"codes": codes},
            )
            return

        task = WorkerTask(**base, status=TaskStatus.PROPOSED.value, context_snapshot=ctx)
        db.add(task)
        db.flush()
        events.log_event(
            db, events.TASK_CREATED, f"Task created for {customer.external_ref}.",
            run_id=run.id, task_id=task.id,
            data={"data_gaps": [g["code"] for g in ctx["data_gaps"]]},
        )

        try:
            msg = self.generator.generate(run.goal, ctx, result.to_dict())
            violations = validate_message(msg.text, ctx)
            if violations and not isinstance(self.generator, TemplateGenerator):
                events.log_event(
                    db, events.MESSAGE_DRAFTED,
                    f"Generated message failed guardrails ({', '.join(violations)}); "
                    "using labelled fallback template instead.",
                    run_id=run.id, task_id=task.id, level="WARN",
                    data={"violations": violations, "rejected_text": msg.text,
                          "generator": msg.generated_by},
                )
                msg = TemplateGenerator().generate(run.goal, ctx, result.to_dict())
                violations = validate_message(msg.text, ctx)
            if violations:
                raise ValueError("Guardrails rejected message: " + ", ".join(violations))
        except Exception as exc:  # generation must never crash the run
            task.status = TaskStatus.FAILED.value
            task.last_error = f"GENERATION_FAILED: {exc}"[:500]
            events.log_event(
                db, events.SEND_FAILED, f"Message generation failed for {customer.external_ref}.",
                run_id=run.id, task_id=task.id, level="ERROR", data={"error": str(exc)},
            )
            return

        task.message_text = msg.text
        task.original_message_text = msg.text
        task.generated_by = msg.generated_by
        task.generation_latency_ms = msg.latency_ms
        task.reason = msg.reason
        task.recommendation = msg.recommendation
        if cart is not None:
            task.cart_value_paise = cart.total_paise
            task.price_snapshot = {i.product.sku: i.product.price_paise for i in cart.items}
        task.status = TaskStatus.AWAITING_APPROVAL.value
        events.log_event(
            db, events.MESSAGE_DRAFTED, f"Message drafted by {msg.generated_by}.",
            run_id=run.id, task_id=task.id,
            data={"generated_by": msg.generated_by, "latency_ms": msg.latency_ms,
                  "generation_trail": msg.recommendation.get("generation_trail")},
        )
        events.log_event(
            db, events.APPROVAL_REQUESTED, f"Awaiting merchant approval for {customer.external_ref}.",
            run_id=run.id, task_id=task.id,
        )

    # ---------------------------------------------------------- pause/resume
    def pause(self, db: Session, run_id: UUID, actor: str = "merchant") -> WorkerRun:
        run = db.get(WorkerRun, run_id)
        if run is None:
            raise LookupError(str(run_id))
        if run.status in (RunStatus.COMPLETED.value, RunStatus.FAILED.value):
            raise ValueError(f"Cannot pause a {run.status} run.")
        if run.status != RunStatus.PAUSED.value:
            run.params = {**run.params, "paused_from": run.status}
            run.status = RunStatus.PAUSED.value
            run.paused_at = _now()
            events.log_event(db, events.RUN_PAUSED, "Run paused: no drafting or sending until resumed.",
                             run_id=run.id, actor=actor)
            db.commit()
        return run

    def resume(self, db: Session, run_id: UUID, actor: str = "merchant") -> WorkerRun:
        run = db.get(WorkerRun, run_id)
        if run is None:
            raise LookupError(str(run_id))
        if run.status != RunStatus.PAUSED.value:
            raise ValueError("Only a PAUSED run can be resumed.")
        run.status = RunStatus.RUNNING.value
        run.paused_at = None
        events.log_event(db, events.RUN_RESUMED, "Run resumed.", run_id=run.id, actor=actor)
        db.commit()
        self.process_run(db, run.id)
        self.execute_approved(db, run.id)
        return db.get(WorkerRun, run.id)

    # ------------------------------------------------------------- execution
    def execute_approved(
        self, db: Session, run_id: UUID | None = None, *, now: datetime | None = None
    ) -> dict:
        """Send every APPROVED / due-RETRYING task (one attempt each).
        Paused runs are skipped. Call again to process retries."""
        now = now or _now()
        q = (
            select(WorkerTask.id)
            .join(WorkerRun, WorkerRun.id == WorkerTask.run_id)
            .where(
                WorkerTask.status.in_([TaskStatus.APPROVED.value, TaskStatus.RETRYING.value]),
                WorkerRun.status != RunStatus.PAUSED.value,
            )
            .order_by(WorkerTask.created_at, WorkerTask.id)
        )
        if run_id is not None:
            q = q.where(WorkerTask.run_id == run_id)
        summary: Counter = Counter()
        touched_runs: set[UUID] = set()
        for task_id in db.scalars(q).all():
            outcome, rid = self._execute_task(db, task_id, now)
            summary[outcome] += 1
            if rid:
                touched_runs.add(rid)
        for rid in touched_runs:
            self._refresh_run_status(db, db.get(WorkerRun, rid))
        db.commit()
        return dict(summary)

    def _execute_task(self, db: Session, task_id: UUID, now: datetime) -> tuple[str, UUID | None]:
        task = db.scalars(
            select(WorkerTask).where(WorkerTask.id == task_id).with_for_update()
        ).first()
        run = db.get(WorkerRun, task.run_id)
        if run.status == RunStatus.PAUSED.value:
            return "skipped_paused", task.run_id
        # Approval can never be bypassed: re-verify under the row lock.
        if (
            task.status not in (TaskStatus.APPROVED.value, TaskStatus.RETRYING.value)
            or task.decided_at is None
            or not task.decided_by
        ):
            db.commit()
            return "not_sendable", task.run_id
        if task.status == TaskStatus.RETRYING.value and task.next_retry_at and task.next_retry_at > now:
            db.commit()
            return "retry_not_due", task.run_id

        stale = self._staleness(task)
        if stale:
            task.status = TaskStatus.STALE.value
            task.last_error = "STALE: " + "; ".join(stale)[:480]
            events.log_event(
                db, events.STALE_DETECTED,
                f"Send blocked for {task.customer.external_ref}: information changed since drafting.",
                run_id=task.run_id, task_id=task.id, level="WARN", data={"changes": stale},
            )
            db.commit()
            return "stale", task.run_id

        task.status = TaskStatus.SENDING.value
        task.attempt_count += 1
        task.next_retry_at = None
        db.commit()  # persist SENDING: if we crash now, recovery sees it

        task = db.get(WorkerTask, task_id)
        try:
            res = self.tool.send(db, task)
        except NotApprovedError:
            task.status = TaskStatus.AWAITING_APPROVAL.value
            db.commit()
            return "blocked_not_approved", task.run_id

        if res.ok:
            task.status = TaskStatus.SENT.value
            task.last_error = None
            task.sent_at = task.sent_at or _now()
            self._record_sent(db, task, res.message_id, res.deduplicated)
            db.commit()
            return ("deduplicated" if res.deduplicated else "sent"), task.run_id

        task.last_error = (res.error or "unknown error")[:500]
        if res.transient and task.attempt_count < task.max_attempts:
            delay = self.retry_base_seconds * (2 ** (task.attempt_count - 1))
            task.status = TaskStatus.RETRYING.value
            task.next_retry_at = now + timedelta(seconds=delay)
            events.log_event(
                db, events.SEND_RETRY_SCHEDULED,
                f"Retry {task.attempt_count + 1}/{task.max_attempts} scheduled in {delay}s.",
                run_id=task.run_id, task_id=task.id, level="WARN",
                data={"attempt": task.attempt_count, "next_retry_at": task.next_retry_at.isoformat()},
            )
            db.commit()
            return "retrying", task.run_id

        task.status = TaskStatus.FAILED.value
        events.log_event(
            db, events.SEND_FAILED,
            f"Giving up on {task.customer.external_ref}: "
            + ("retries exhausted." if res.transient else "permanent failure."),
            run_id=task.run_id, task_id=task.id, level="ERROR",
            data={"attempts": task.attempt_count, "error": task.last_error},
        )
        db.commit()
        return "failed", task.run_id

    def _staleness(self, task: WorkerTask) -> list[str]:
        """Compare what the merchant approved against the world right now."""
        problems: list[str] = []
        cart = task.abandoned_cart
        if cart is not None:
            if cart.status != AbandonedCartStatus.OPEN.value:
                problems.append(f"cart is now {cart.status}")
            for item in cart.items:
                p = item.product
                if not p.is_active or p.stock_quantity < item.quantity:
                    problems.append(f"{p.name} is no longer available")
                drafted = task.price_snapshot.get(p.sku)
                if drafted is not None and drafted != p.price_paise:
                    problems.append(f"{p.name} price changed {drafted}->{p.price_paise} paise")
            if eligibility.purchased_since_abandon(task.customer, cart):
                problems.append("customer already purchased cart items")
        created = task.created_at if task.created_at.tzinfo else task.created_at.replace(tzinfo=timezone.utc)
        for o in task.customer.orders:
            ordered = o.ordered_at if o.ordered_at.tzinfo else o.ordered_at.replace(tzinfo=timezone.utc)
            if ordered > created:
                problems.append(f"customer placed order {o.order_ref} after drafting")
                break
        return problems

    def _record_sent(self, db: Session, task: WorkerTask, message_id: str | None, dedup: bool) -> None:
        already = db.scalars(
            select(FollowUpHistory.id).where(
                FollowUpHistory.customer_id == task.customer_id,
                FollowUpHistory.abandoned_cart_id == task.abandoned_cart_id,
                FollowUpHistory.message_text == task.message_text,
            )
        ).first()
        if not already:
            db.add(
                FollowUpHistory(
                    customer_id=task.customer_id,
                    abandoned_cart_id=task.abandoned_cart_id,
                    message_text=task.message_text,
                    sent_at=_now(),
                    outcome=FollowUpOutcome.UNKNOWN.value,
                    is_simulated=True,
                )
            )
        memory.remember(
            db, task.customer_id, "last_followup",
            {"task_id": str(task.id), "message_id": message_id, "at": _now().isoformat(),
             "simulated": True},
            source_task_id=task.id,
        )

    # --------------------------------------------------------------- recovery
    def recover_interrupted(self, db: Session, *, execute: bool = True) -> dict:
        """Call on startup. Safe to call any number of times.

        * SENDING tasks (crashed mid-send) -> RETRYING. The idempotency key
          guarantees the retry cannot create a second message.
        * RUNNING runs -> finish drafting candidates (already-drafted ones are skipped).
        * Optionally send what is APPROVED. AWAITING_APPROVAL tasks are never touched.
        """
        recovered = 0
        for task in db.scalars(
            select(WorkerTask).where(WorkerTask.status == TaskStatus.SENDING.value)
        ).all():
            task.status = TaskStatus.RETRYING.value
            task.next_retry_at = None
            events.log_event(
                db, events.RUN_RECOVERED,
                f"Recovered task for {task.customer.external_ref} interrupted mid-send.",
                run_id=task.run_id, task_id=task.id, level="WARN",
                data={"previous": "SENDING", "attempts_so_far": task.attempt_count},
            )
            recovered += 1
        db.commit()

        resumed = 0
        for run_id in db.scalars(
            select(WorkerRun.id).where(WorkerRun.status == RunStatus.RUNNING.value)
        ).all():
            self.process_run(db, run_id)
            resumed += 1

        summary = self.execute_approved(db) if execute else {}
        return {"tasks_recovered": recovered, "runs_resumed": resumed, "execution": summary}

    # ----------------------------------------------------------------- status
    def _refresh_run_status(self, db: Session, run: WorkerRun) -> None:
        if run.status == RunStatus.PAUSED.value:
            return
        counts = Counter(
            db.scalars(select(WorkerTask.status).where(WorkerTask.run_id == run.id)).all()
        )
        run.summary = dict(counts)
        if counts.get(TaskStatus.AWAITING_APPROVAL.value):
            run.status = RunStatus.AWAITING_APPROVAL.value
        elif any(counts.get(s) for s in (TaskStatus.APPROVED.value, TaskStatus.SENDING.value,
                                         TaskStatus.RETRYING.value, TaskStatus.PROPOSED.value)):
            run.status = RunStatus.RUNNING.value
        else:
            if run.status != RunStatus.COMPLETED.value:
                events.log_event(db, events.RUN_COMPLETED, "Run completed.", run_id=run.id,
                                 data={"summary": dict(counts)})
            run.status = RunStatus.COMPLETED.value
            run.completed_at = run.completed_at or _now()