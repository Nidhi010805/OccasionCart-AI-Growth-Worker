"""AI Growth Worker API (merchant-only).

Every route requires `require_merchant` (X-Merchant-Key header, see
app/core/security.py). The merchant identity it returns is written into
approval/rejection audit events.

/growth/dev/* routes change SYNTHETIC data to demonstrate adverse scenarios
(price change, stock-out, tool outage, customer purchase). They return 404
unless APP_ENV=development.
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import require_merchant
from app.models.growth import (
    Customer,
    GrowthGoal,
    OutboundMessage,
    WorkerEvent,
    WorkerRun,
    WorkerTask,
)
from app.services.growth import approval, outcomes, simulate
from app.services.growth.llm_generator import build_generator
from app.services.growth.messaging_tool import SimulatedMessagingTool
from app.services.growth.worker import GrowthWorker

router = APIRouter(prefix="/growth", tags=["AI Growth Worker"])


# ----------------------------------------------------------- runtime state
class _Runtime:
    """Process-wide messaging tool, so a simulated outage persists between
    requests. Everything the worker needs to RESUME lives in Postgres, not
    here: losing this object loses only the outage toggle."""

    def __init__(self) -> None:
        self.tool = SimulatedMessagingTool()

    def worker(self, mode: str | None = "template") -> GrowthWorker:
        return GrowthWorker(generator=build_generator(mode), tool=self.tool)


runtime = _Runtime()


# ------------------------------------------------------------ serialisers
def _dt(v):
    return v.isoformat() if v else None


def run_out(r: WorkerRun) -> dict:
    return {
        "id": str(r.id), "goal": r.goal, "status": r.status, "llm_mode": r.llm_mode,
        "summary": r.summary, "created_at": _dt(r.created_at),
        "paused_at": _dt(r.paused_at), "completed_at": _dt(r.completed_at),
    }


def task_out(t: WorkerTask, *, full: bool = False) -> dict:
    out = {
        "id": str(t.id), "run_id": str(t.run_id), "status": t.status,
        "customer_ref": t.customer.external_ref, "customer_name": t.customer.name,
        "eligibility_code": (t.eligibility or {}).get("code"),
        "reason": t.reason, "message_text": t.message_text,
        "original_message_text": t.original_message_text,
        "edited": bool(t.original_message_text) and t.message_text != t.original_message_text,
        "generated_by": t.generated_by, "generation_latency_ms": t.generation_latency_ms,
        "cart_value_paise": t.cart_value_paise, "attempt_count": t.attempt_count,
        "max_attempts": t.max_attempts, "next_retry_at": _dt(t.next_retry_at),
        "last_error": t.last_error, "decided_by": t.decided_by, "decided_at": _dt(t.decided_at),
        "sent_at": _dt(t.sent_at), "outcome": t.outcome,
        "outcome_value_paise": t.outcome_value_paise, "outcome_order_ref": t.outcome_order_ref,
        "created_at": _dt(t.created_at),
    }
    if full:
        out.update(
            eligibility=t.eligibility, context_snapshot=t.context_snapshot,
            recommendation=t.recommendation, price_snapshot=t.price_snapshot,
        )
    return out


def event_out(e: WorkerEvent) -> dict:
    return {
        "id": str(e.id), "run_id": str(e.run_id) if e.run_id else None,
        "task_id": str(e.task_id) if e.task_id else None, "event_type": e.event_type,
        "level": e.level, "actor": e.actor, "message": e.message, "data": e.data,
        "created_at": _dt(e.created_at),
    }


def _get_task(db: Session, task_id: UUID) -> WorkerTask:
    t = db.get(WorkerTask, task_id)
    if t is None:
        raise HTTPException(404, {"code": "TASK_NOT_FOUND", "message": "Task not found."})
    return t


def _decision_error(exc: Exception) -> HTTPException:
    if isinstance(exc, approval.TaskNotFound):
        return HTTPException(404, {"code": "TASK_NOT_FOUND", "message": str(exc)})
    if isinstance(exc, approval.MessageValidationError):
        return HTTPException(422, {"code": "GUARDRAIL_VIOLATION", "violations": exc.violations,
                                   "message": str(exc)})
    return HTTPException(409, {"code": "INVALID_TRANSITION", "message": str(exc)})


# --------------------------------------------------------------- requests
class StartRunRequest(BaseModel):
    goal: GrowthGoal
    generator: str = Field(
        default="template",
        description="template | primary | secondary | chain (primary > secondary > template)",
    )


class ApproveRequest(BaseModel):
    edited_text: str | None = None


class EditRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1000)


class RejectRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=300)


class BulkRequest(BaseModel):
    task_ids: list[UUID]
    reason: str | None = None


# ------------------------------------------------------------------ goals
@router.get("/goals")
def list_goals(_: str = Depends(require_merchant)) -> list[dict]:
    s = get_settings()
    return [
        {
            "goal": GrowthGoal.RECOVER_ABANDONED_CARTS.value,
            "description": "Remind opted-in customers about carts left for "
            f"{s.growth_abandoned_min_hours}h+, only while items and prices are unchanged.",
            "success_metric": "Share of sent reminders followed by a purchase of cart items "
            f"within {s.growth_attribution_window_days} days.",
        },
        {
            "goal": GrowthGoal.INCREASE_REPEAT_PURCHASES.value,
            "description": f"Nudge past buyers inactive for {s.growth_inactive_days}+ days.",
            "success_metric": "Share of sent nudges followed by any purchase within "
            f"{s.growth_attribution_window_days} days.",
        },
    ]


# ------------------------------------------------------------------- runs
@router.post("/runs", status_code=status.HTTP_201_CREATED)
def start_run(
    payload: StartRunRequest, db: Session = Depends(get_db),
    actor: str = Depends(require_merchant),
) -> dict:
    try:
        worker = runtime.worker(payload.generator)
    except ValueError as exc:
        raise HTTPException(422, {"code": "GENERATOR_NOT_CONFIGURED", "message": str(exc)})
    run = worker.start_run(db, payload.goal.value, actor=actor, generator_mode=payload.generator)
    return run_out(run)


@router.get("/runs")
def list_runs(
    limit: int = Query(20, le=100), db: Session = Depends(get_db),
    _: str = Depends(require_merchant),
) -> list[dict]:
    runs = db.scalars(select(WorkerRun).order_by(WorkerRun.created_at.desc()).limit(limit)).all()
    return [run_out(r) for r in runs]


@router.get("/runs/{run_id}")
def get_run(run_id: UUID, db: Session = Depends(get_db), _: str = Depends(require_merchant)):
    run = db.get(WorkerRun, run_id)
    if run is None:
        raise HTTPException(404, {"code": "RUN_NOT_FOUND", "message": "Run not found."})
    tasks = db.scalars(
        select(WorkerTask).where(WorkerTask.run_id == run_id).order_by(WorkerTask.created_at)
    ).all()
    return {**run_out(run), "tasks": [task_out(t) for t in tasks]}


@router.post("/runs/{run_id}/pause")
def pause_run(run_id: UUID, db: Session = Depends(get_db), actor: str = Depends(require_merchant)):
    try:
        return run_out(runtime.worker().pause(db, run_id, actor))
    except LookupError:
        raise HTTPException(404, {"code": "RUN_NOT_FOUND", "message": "Run not found."})
    except ValueError as exc:
        raise HTTPException(409, {"code": "INVALID_TRANSITION", "message": str(exc)})


@router.post("/runs/{run_id}/resume")
def resume_run(run_id: UUID, db: Session = Depends(get_db), actor: str = Depends(require_merchant)):
    try:
        run = db.get(WorkerRun, run_id)
        mode = (run.params or {}).get("generator_mode") if run else None
        return run_out(runtime.worker(mode or "template").resume(db, run_id, actor))
    except LookupError:
        raise HTTPException(404, {"code": "RUN_NOT_FOUND", "message": "Run not found."})
    except ValueError as exc:
        raise HTTPException(409, {"code": "INVALID_TRANSITION", "message": str(exc)})


# ------------------------------------------------------------------ tasks
@router.get("/tasks")
def list_tasks(
    status_filter: str | None = Query(None, alias="status"),
    run_id: UUID | None = None, limit: int = Query(100, le=500),
    db: Session = Depends(get_db), _: str = Depends(require_merchant),
) -> list[dict]:
    q = select(WorkerTask).order_by(WorkerTask.created_at.desc()).limit(limit)
    if status_filter:
        q = q.where(WorkerTask.status == status_filter.upper())
    if run_id:
        q = q.where(WorkerTask.run_id == run_id)
    return [task_out(t) for t in db.scalars(q).all()]


@router.get("/tasks/{task_id}")
def get_task(task_id: UUID, db: Session = Depends(get_db), _: str = Depends(require_merchant)):
    t = _get_task(db, task_id)
    evs = db.scalars(
        select(WorkerEvent).where(WorkerEvent.task_id == task_id).order_by(WorkerEvent.created_at)
    ).all()
    msgs = db.scalars(select(OutboundMessage).where(OutboundMessage.task_id == task_id)).all()
    return {
        **task_out(t, full=True),
        "events": [event_out(e) for e in evs],
        "outbound_messages": [
            {"id": str(m.id), "status": m.status, "attempt": m.attempt, "body": m.body,
             "provider_message_id": m.provider_message_id, "error": m.error,
             "idempotency_key": m.idempotency_key, "is_simulated": m.is_simulated}
            for m in msgs
        ],
    }


@router.post("/tasks/{task_id}/approve")
def approve_task(
    task_id: UUID, payload: ApproveRequest | None = None, db: Session = Depends(get_db),
    actor: str = Depends(require_merchant),
):
    try:
        t = approval.approve(db, task_id, actor, (payload.edited_text if payload else None))
    except (approval.TaskNotFound, approval.InvalidTransition,
            approval.MessageValidationError) as exc:
        raise _decision_error(exc)
    return task_out(t)


@router.post("/tasks/{task_id}/edit")
def edit_task(
    task_id: UUID, payload: EditRequest, db: Session = Depends(get_db),
    actor: str = Depends(require_merchant),
):
    try:
        t = approval.edit_message(db, task_id, actor, payload.text)
    except (approval.TaskNotFound, approval.InvalidTransition,
            approval.MessageValidationError) as exc:
        raise _decision_error(exc)
    return task_out(t)


@router.post("/tasks/{task_id}/reject")
def reject_task(
    task_id: UUID, payload: RejectRequest | None = None, db: Session = Depends(get_db),
    actor: str = Depends(require_merchant),
):
    try:
        t = approval.reject(db, task_id, actor, payload.reason if payload else None)
    except (approval.TaskNotFound, approval.InvalidTransition) as exc:
        raise _decision_error(exc)
    return task_out(t)


@router.post("/tasks/approve-bulk")
def approve_bulk(payload: BulkRequest, db: Session = Depends(get_db),
                 actor: str = Depends(require_merchant)):
    return [r.__dict__ | {"task_id": str(r.task_id)}
            for r in approval.approve_many(db, payload.task_ids, actor)]


@router.post("/tasks/reject-bulk")
def reject_bulk(payload: BulkRequest, db: Session = Depends(get_db),
                actor: str = Depends(require_merchant)):
    return [r.__dict__ | {"task_id": str(r.task_id)}
            for r in approval.reject_many(db, payload.task_ids, actor, payload.reason)]


# -------------------------------------------------------------- execution
@router.post("/execute")
def execute(run_id: UUID | None = None, db: Session = Depends(get_db),
            _: str = Depends(require_merchant)) -> dict:
    """Send every APPROVED task and every RETRYING task whose backoff is due."""
    return runtime.worker().execute_approved(db, run_id)


@router.post("/recover")
def recover(db: Session = Depends(get_db), _: str = Depends(require_merchant)) -> dict:
    """What the API does on startup; safe to call any number of times."""
    return runtime.worker().recover_interrupted(db)


@router.post("/outcomes/attribute")
def attribute(db: Session = Depends(get_db), _: str = Depends(require_merchant)) -> dict:
    return outcomes.attribute_outcomes(db)


@router.get("/metrics")
def metrics(goal: GrowthGoal | None = None, run_id: UUID | None = None,
            db: Session = Depends(get_db), _: str = Depends(require_merchant)) -> dict:
    return outcomes.goal_metrics(db, goal.value if goal else None, run_id)


@router.get("/events")
def list_events(
    run_id: UUID | None = None, task_id: UUID | None = None,
    limit: int = Query(200, le=1000), db: Session = Depends(get_db),
    _: str = Depends(require_merchant),
) -> list[dict]:
    q = select(WorkerEvent).order_by(WorkerEvent.created_at.desc()).limit(limit)
    if run_id:
        q = q.where(WorkerEvent.run_id == run_id)
    if task_id:
        q = q.where(WorkerEvent.task_id == task_id)
    return [event_out(e) for e in db.scalars(q).all()]


@router.get("/customers")
def list_customers(db: Session = Depends(get_db), _: str = Depends(require_merchant)):
    rows = db.scalars(select(Customer).order_by(Customer.external_ref)).all()
    return [
        {"ref": c.external_ref, "name": c.name, "has_phone": bool(c.phone),
         "messaging_consent": c.messaging_consent, "orders": len(c.orders),
         "open_carts": sum(k.status == "OPEN" for k in c.abandoned_carts),
         "is_synthetic": c.is_synthetic}
        for c in rows
    ]


# ------------------------------------------------- dev-only simulations
def _dev_only() -> None:
    if get_settings().app_env != "development":
        raise HTTPException(404, {"code": "NOT_FOUND", "message": "Not found."})


class OutageRequest(BaseModel):
    failure_rate: float = Field(ge=0.0, le=1.0)


class PriceRequest(BaseModel):
    sku: str
    price_paise: int = Field(gt=0)


class StockRequest(BaseModel):
    sku: str
    quantity: int = Field(ge=0)


class CustomerRefRequest(BaseModel):
    customer_ref: str


@router.post("/dev/seed")
def dev_seed(reset: bool = False, db: Session = Depends(get_db),
             _: str = Depends(require_merchant)) -> dict:
    _dev_only()
    from scripts import seed_growth_demo

    restored = 0
    if reset:
        restored = simulate.undo_product_changes(db)
        seed_growth_demo.reset(db)
    return {"created": seed_growth_demo.seed(db), "products_restored": restored}


@router.post("/dev/tool-outage")
def dev_tool_outage(payload: OutageRequest, _: str = Depends(require_merchant)) -> dict:
    """failure_rate=1.0 -> messaging provider 'down'; 0 -> healthy."""
    _dev_only()
    runtime.tool.failure_rate = payload.failure_rate
    return {"failure_rate": runtime.tool.failure_rate}


@router.post("/dev/price")
def dev_price(payload: PriceRequest, db: Session = Depends(get_db),
              _: str = Depends(require_merchant)) -> dict:
    _dev_only()
    try:
        p = simulate.change_price(db, payload.sku, payload.price_paise)
    except LookupError:
        raise HTTPException(404, {"code": "PRODUCT_NOT_FOUND", "message": payload.sku})
    return {"sku": p.sku, "price_paise": p.price_paise}


@router.post("/dev/stock")
def dev_stock(payload: StockRequest, db: Session = Depends(get_db),
              _: str = Depends(require_merchant)) -> dict:
    _dev_only()
    try:
        p = simulate.set_stock(db, payload.sku, payload.quantity)
    except LookupError:
        raise HTTPException(404, {"code": "PRODUCT_NOT_FOUND", "message": payload.sku})
    return {"sku": p.sku, "stock_quantity": p.stock_quantity}


@router.post("/dev/purchase-cart")
def dev_purchase(payload: CustomerRefRequest, db: Session = Depends(get_db),
                 _: str = Depends(require_merchant)) -> dict:
    _dev_only()
    try:
        o = simulate.purchase_cart(db, payload.customer_ref)
    except (LookupError, simulate.NotSyntheticError) as exc:
        raise HTTPException(404, {"code": "NOT_FOUND", "message": str(exc)})
    return {"order_ref": o.order_ref, "total_paise": o.total_paise}


@router.post("/dev/opt-out")
def dev_opt_out(payload: CustomerRefRequest, db: Session = Depends(get_db),
                _: str = Depends(require_merchant)) -> dict:
    _dev_only()
    try:
        c = simulate.opt_out(db, payload.customer_ref)
    except (LookupError, simulate.NotSyntheticError) as exc:
        raise HTTPException(404, {"code": "NOT_FOUND", "message": str(exc)})
    return {"customer_ref": c.external_ref, "messaging_consent": c.messaging_consent}
