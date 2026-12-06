"""Outcome measurement: did a follow-up actually lead to a purchase?

Deterministic attribution, no LLM involved:

* A SENT task is CONVERTED if the customer places a qualifying order after
  the message was sent and inside the attribution window
  (GROWTH_ATTRIBUTION_WINDOW_DAYS, default 7):
    - RECOVER_ABANDONED_CARTS: the order contains at least one product from
      the abandoned cart. Value = paise of those matching items only.
    - INCREASE_REPEAT_PURCHASES: any order. Value = order total.
* If the window closes with no qualifying order -> NO_CONVERSION.
* If the customer opted out after the message -> OPTED_OUT (wins over the rest).

Known limitation (documented in docs/EVALUATION.md): this is last-touch
attribution with no control group, so it measures "bought after a reminder",
not "bought BECAUSE of a reminder". The holdout design that would measure
real lift is described there as the next step.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from statistics import median
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.models.growth import (
    AbandonedCartStatus,
    Customer,
    CustomerOrder,
    FollowUpHistory,
    FollowUpOutcome,
    GrowthGoal,
    TaskOutcome,
    TaskStatus,
    WorkerRun,
    WorkerTask,
)
from app.services.growth import events, memory

TERMINAL_STATUSES = (
    TaskStatus.SENT.value,
    TaskStatus.REJECTED.value,
    TaskStatus.STALE.value,
    TaskStatus.SKIPPED.value,
    TaskStatus.FAILED.value,
)


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _qualifying_value(task: WorkerTask, order: CustomerOrder) -> int | None:
    """Paise attributable to this task from this order, or None."""
    if task.run.goal == GrowthGoal.RECOVER_ABANDONED_CARTS.value:
        cart = task.abandoned_cart
        if cart is None:
            return None
        cart_pids = {str(i.product_id) for i in cart.items}
        value = sum(
            int(it.get("unit_price_paise", 0)) * int(it.get("quantity", 1))
            for it in order.items
            if it.get("product_id") in cart_pids
        )
        return value or None
    return order.total_paise


def _followup_row(db: Session, task: WorkerTask) -> FollowUpHistory | None:
    return db.scalars(
        select(FollowUpHistory)
        .where(
            FollowUpHistory.customer_id == task.customer_id,
            FollowUpHistory.abandoned_cart_id == task.abandoned_cart_id,
            FollowUpHistory.message_text == task.message_text,
        )
        .order_by(FollowUpHistory.sent_at.desc())
    ).first()


def attribute_outcomes(
    db: Session, *, now: datetime | None = None, settings: Settings | None = None
) -> dict:
    """Measure every SENT task that has no outcome yet. Idempotent."""
    s = settings or get_settings()
    now = now or datetime.now(timezone.utc)
    window = timedelta(days=s.growth_attribution_window_days)
    summary: Counter = Counter()

    tasks = db.scalars(
        select(WorkerTask).where(
            WorkerTask.status == TaskStatus.SENT.value, WorkerTask.outcome.is_(None)
        )
    ).all()
    for task in tasks:
        if task.sent_at is None:
            summary["missing_sent_at"] += 1
            continue
        sent = _aware(task.sent_at)
        customer: Customer = task.customer
        fup = _followup_row(db, task)

        opt_outs = sorted(
            _aware(f.outcome_at or f.sent_at)
            for f in customer.follow_ups
            if f.outcome == FollowUpOutcome.OPTED_OUT.value
            and _aware(f.outcome_at or f.sent_at) > sent
        )
        if opt_outs:
            _set(db, task, fup, TaskOutcome.OPTED_OUT, None, None, opt_outs[0])
            summary["opted_out"] += 1
            continue

        orders = sorted(
            (o for o in customer.orders if sent < _aware(o.ordered_at) <= sent + window),
            key=lambda o: _aware(o.ordered_at),
        )
        hit = next(((o, v) for o in orders if (v := _qualifying_value(task, o))), None)
        if hit:
            order, value = hit
            _set(db, task, fup, TaskOutcome.CONVERTED, value, order.order_ref,
                 _aware(order.ordered_at))
            cart = task.abandoned_cart
            if cart is not None and cart.status == AbandonedCartStatus.OPEN.value:
                cart.status = AbandonedCartStatus.RECOVERED.value
                cart.recovered_at = _aware(order.ordered_at)
                cart.recovered_value_paise = value
            summary["converted"] += 1
        elif now > sent + window:
            _set(db, task, fup, TaskOutcome.NO_CONVERSION, None, None, sent + window)
            summary["no_conversion"] += 1
        else:
            summary["window_open"] += 1
    db.commit()
    return dict(summary)


def _set(db, task, fup, outcome: TaskOutcome, value, order_ref, at) -> None:
    task.outcome = outcome.value
    task.outcome_value_paise = value
    task.outcome_order_ref = order_ref
    task.outcome_at = at
    if fup is not None and outcome != TaskOutcome.OPTED_OUT:
        fup.outcome = (
            FollowUpOutcome.PURCHASED.value
            if outcome == TaskOutcome.CONVERTED
            else FollowUpOutcome.NO_RESPONSE.value
        )
        fup.outcome_at = at
    memory.remember(
        db, task.customer_id, "last_outcome",
        {"outcome": outcome.value, "value_paise": value, "order_ref": order_ref,
         "at": at.isoformat(), "task_id": str(task.id)},
        source_task_id=task.id,
    )
    events.log_event(
        db, "OUTCOME_MEASURED",
        f"{task.customer.external_ref}: {outcome.value}"
        + (f" ({order_ref}, {value} paise)" if order_ref else ""),
        run_id=task.run_id, task_id=task.id,
        data={"outcome": outcome.value, "value_paise": value, "order_ref": order_ref},
    )


# ---------------------------------------------------------------- metrics
def goal_metrics(
    db: Session, goal: str | None = None, run_id: UUID | None = None,
    *, settings: Settings | None = None,
) -> dict:
    """Funnel + outcome metrics and the Definition of Done for a goal/run."""
    s = settings or get_settings()
    q = select(WorkerTask).join(WorkerRun, WorkerRun.id == WorkerTask.run_id)
    if goal:
        q = q.where(WorkerRun.goal == goal)
    if run_id:
        q = q.where(WorkerTask.run_id == run_id)
    tasks = db.scalars(q).all()

    status = Counter(t.status for t in tasks)
    skipped_reasons = Counter(
        (t.eligibility or {}).get("code", "UNKNOWN")
        for t in tasks if t.status == TaskStatus.SKIPPED.value
    )
    drafted = [t for t in tasks if t.original_message_text]
    decided = [t for t in drafted if t.decided_at is not None]
    approved = [t for t in decided if t.status != TaskStatus.REJECTED.value]
    edited = [t for t in approved if t.message_text != t.original_message_text]
    sent = [t for t in tasks if t.status == TaskStatus.SENT.value]
    measured = [t for t in sent if t.outcome]
    converted = [t for t in measured if t.outcome == TaskOutcome.CONVERTED.value]
    generated_by = Counter(t.generated_by for t in drafted)

    def rate(a, b):
        return round(len(a) / len(b), 3) if b else None

    approve_secs = [
        (_aware(t.decided_at) - _aware(t.created_at)).total_seconds() for t in decided
    ]
    conversion_rate = rate(converted, measured)
    open_tasks = [t for t in tasks if t.status not in TERMINAL_STATUSES]

    dod = {
        "every_candidate_has_a_decision": not any(
            t.status == TaskStatus.PROPOSED.value for t in tasks
        ),
        "no_task_waiting_on_merchant_or_tool": not open_tasks,
        "every_sent_message_measured": len(measured) == len(sent),
        "no_unauthorised_send": all(t.decided_by for t in sent),
        "target_conversion_rate": s.growth_target_conversion_rate,
        "target_met": (
            conversion_rate is not None and conversion_rate >= s.growth_target_conversion_rate
        ),
    }
    dod["done"] = all(
        v for k, v in dod.items() if k not in ("target_conversion_rate", "target_met")
    )

    return {
        "goal": goal,
        "run_id": str(run_id) if run_id else None,
        "funnel": {
            "candidates_evaluated": len(tasks),
            "skipped": status.get(TaskStatus.SKIPPED.value, 0),
            "drafted": len(drafted),
            "approved": len(approved),
            "rejected": status.get(TaskStatus.REJECTED.value, 0),
            "edited_before_approval": len(edited),
            "sent": len(sent),
            "stale_blocked": status.get(TaskStatus.STALE.value, 0),
            "failed": status.get(TaskStatus.FAILED.value, 0),
            "awaiting_approval": status.get(TaskStatus.AWAITING_APPROVAL.value, 0),
        },
        "skipped_by_reason": dict(skipped_reasons),
        "generated_by": dict(generated_by),
        "rates": {
            "approval_rate": rate(approved, decided),
            "edit_rate": rate(edited, approved),
            "conversion_rate": conversion_rate,
        },
        "outcomes": {
            "measured": len(measured),
            "converted": len(converted),
            "no_conversion": sum(t.outcome == TaskOutcome.NO_CONVERSION.value for t in measured),
            "opted_out": sum(t.outcome == TaskOutcome.OPTED_OUT.value for t in measured),
            "attribution_window_open": len(sent) - len(measured),
            "converted_value_paise": sum(t.outcome_value_paise or 0 for t in converted),
        },
        "median_seconds_to_merchant_decision": median(approve_secs) if approve_secs else None,
        "definition_of_done": dod,
        "simulated": True,
        "note": (
            "All customers, messages and purchases are SYNTHETIC. Conversion is "
            "last-touch attribution without a control group: it shows purchases "
            "after a reminder, not proven causal lift."
        ),
    }
