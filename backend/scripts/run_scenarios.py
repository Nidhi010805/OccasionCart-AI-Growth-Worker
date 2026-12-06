"""Run the evaluation scenarios end-to-end and write execution traces.

    python -m scripts.run_scenarios            # all scenarios
    python -m scripts.run_scenarios happy_path price_changed

Needs DATABASE_URL, the product catalog (python -m scripts.seed_products)
and runs against SYNTHETIC customers only: every scenario starts with
`seed_growth_demo --reset`, and any product price/stock it changes is
restored afterwards.

Writes:
  docs/traces/<scenario>.md   human-readable timeline of worker events
  docs/traces/traces.json     every event, machine-readable
  docs/eval/scenario_results.md   pass/fail table used by docs/EVALUATION.md

The worker, approval service, guardrails and messaging tool are the real
production code. The only simulated parts are the messaging provider
(SimulatedMessagingTool) and customer behaviour (services/growth/simulate.py).
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.models.growth import (
    GrowthGoal,
    OutboundMessage,
    TaskStatus,
    WorkerEvent,
    WorkerTask,
)
from app.models.product import Product
from app.services.growth import approval, outcomes, simulate
from app.services.growth.approval import MessageValidationError
from app.services.growth.generator import TemplateGenerator
from app.services.growth.llm_generator import FallbackChainGenerator, LLMGenerator
from app.services.growth.messaging_tool import NotApprovedError, SimulatedMessagingTool
from app.services.growth.worker import GrowthWorker
from scripts import seed_growth_demo

ROOT = Path(__file__).resolve().parents[2]
TRACES = ROOT / "docs" / "traces"
EVAL = ROOT / "docs" / "eval"
RECOVER = GrowthGoal.RECOVER_ABANDONED_CARTS.value
REPEAT = GrowthGoal.INCREASE_REPEAT_PURCHASES.value
MERCHANT = "merchant:demo"


@dataclass
class Result:
    name: str
    title: str
    kind: str  # "success" | "adverse"
    checks: list[tuple[str, bool]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    run_ids: list = field(default_factory=list)

    def expect(self, label: str, ok: bool) -> None:
        self.checks.append((label, bool(ok)))

    @property
    def passed(self) -> bool:
        return all(ok for _, ok in self.checks)


def worker(fail_first=None, generator=None) -> GrowthWorker:
    return GrowthWorker(
        generator=generator or TemplateGenerator(),
        tool=SimulatedMessagingTool(failure_rate=0, fail_first=fail_first),
        retry_base_seconds=0,
    )


def tasks(db: Session, run) -> dict[str, WorkerTask]:
    rows = db.scalars(select(WorkerTask).where(WorkerTask.run_id == run.id)).all()
    return {t.customer.external_ref: t for t in rows}


def n_messages(db: Session, status: str | None = None) -> int:
    q = select(func.count()).select_from(OutboundMessage)
    if status:
        q = q.where(OutboundMessage.status == status)
    return db.scalar(q)


def cart_sku(t: WorkerTask) -> str:
    return t.abandoned_cart.items[0].product.sku


# ------------------------------------------------------------ scenarios
def happy_path(db: Session, r: Result) -> None:
    w = worker()
    run = w.start_run(db, RECOVER, actor=MERCHANT)
    r.run_ids.append(run.id)
    t = tasks(db, run)
    drafted = sorted(k for k, v in t.items() if v.status == TaskStatus.AWAITING_APPROVAL.value)
    r.expect("3 eligible customers drafted (DEMO-1001, 1002, 1006)",
             drafted == ["DEMO-1001", "DEMO-1002", "DEMO-1006"])
    r.expect("nothing sent before approval", n_messages(db) == 0)

    approval.approve(db, t["DEMO-1001"].id, MERCHANT)
    approval.approve(db, t["DEMO-1002"].id, MERCHANT, edited_text=(
        "Hi Priya! The pieces you saved for your festive look are still in your cart. "
        "Would you like me to help you complete the order?"))
    approval.reject(db, t["DEMO-1006"].id, MERCHANT, "No name on file; I will call instead.")
    r.expect("2 sent after approval", w.execute_approved(db, run.id) == {"sent": 2})
    r.expect("re-running execute sends nothing", w.execute_approved(db, run.id) == {})

    order = simulate.purchase_cart(db, "DEMO-1001")
    r.notes.append(f"[SIM] DEMO-1001 bought the cart items ({order.order_ref}).")
    r.expect("purchase attributed to the reminder",
             outcomes.attribute_outcomes(db) == {"converted": 1, "window_open": 1})
    later = datetime.now(timezone.utc) + timedelta(
        days=get_settings().growth_attribution_window_days + 1)
    r.expect("Priya: window closes with no purchase",
             outcomes.attribute_outcomes(db, now=later) == {"no_conversion": 1})

    m = outcomes.goal_metrics(db, RECOVER, run.id)
    r.notes.append("Metrics: " + json.dumps({**m["funnel"], **m["rates"],
                                             **{"converted_value_paise":
                                                m["outcomes"]["converted_value_paise"]}}))
    r.notes.append("Definition of Done: " + json.dumps(m["definition_of_done"]))
    r.expect("Definition of Done satisfied", m["definition_of_done"]["done"])
    r.expect("conversion rate 1/2", m["rates"]["conversion_rate"] == 0.5)


def price_changed(db: Session, r: Result) -> None:
    w = worker()
    run = w.start_run(db, RECOVER, actor=MERCHANT)
    r.run_ids.append(run.id)
    t = tasks(db, run)
    r.expect("DEMO-1003 skipped at drafting: price already changed",
             t["DEMO-1003"].eligibility["code"] == "STALE_PRICE")
    approval.approve(db, t["DEMO-1001"].id, MERCHANT)
    p = db.scalars(select(Product).where(Product.sku == cart_sku(t["DEMO-1001"]))).one()
    simulate.change_price(db, p.sku, int(p.price_paise * 1.10))
    r.notes.append(f"[SIM] {p.sku} price raised 10% AFTER the merchant approved.")
    r.expect("send blocked as STALE", w.execute_approved(db, run.id) == {"stale": 1})
    db.refresh(t["DEMO-1001"])
    r.expect("task is STALE with reason", t["DEMO-1001"].status == TaskStatus.STALE.value
             and "price changed" in (t["DEMO-1001"].last_error or ""))
    r.expect("no message sent", n_messages(db) == 0)


def out_of_stock(db: Session, r: Result) -> None:
    w = worker()
    run = w.start_run(db, RECOVER, actor=MERCHANT)
    r.run_ids.append(run.id)
    t = tasks(db, run)
    r.expect("DEMO-1004 skipped at drafting: item out of stock",
             t["DEMO-1004"].eligibility["code"] == "ITEM_UNAVAILABLE")
    approval.approve(db, t["DEMO-1002"].id, MERCHANT)
    sku = cart_sku(t["DEMO-1002"])
    simulate.set_stock(db, sku, 0)
    r.notes.append(f"[SIM] {sku} sold out AFTER approval.")
    r.expect("send blocked as STALE", w.execute_approved(db, run.id) == {"stale": 1})
    r.expect("no message sent", n_messages(db) == 0)


def tool_outage(db: Session, r: Result) -> None:
    # DEMO-1001: provider down for 5 attempts (more than max_attempts=3).
    # DEMO-1002: provider fails once, then recovers.
    w = worker(fail_first={"DEMO-1001": 5, "DEMO-1002": 1})
    run = w.start_run(db, RECOVER, actor=MERCHANT)
    r.run_ids.append(run.id)
    t = tasks(db, run)
    approval.approve(db, t["DEMO-1001"].id, MERCHANT)
    approval.approve(db, t["DEMO-1002"].id, MERCHANT)
    rounds = [w.execute_approved(db, run.id) for _ in range(4)]
    r.notes.append(f"execute() results per round: {rounds}")
    db.refresh(t["DEMO-1001"])
    db.refresh(t["DEMO-1002"])
    r.expect("DEMO-1002 sent on attempt 2", t["DEMO-1002"].status == TaskStatus.SENT.value
             and t["DEMO-1002"].attempt_count == 2)
    r.expect("DEMO-1001 FAILED after 3 attempts (retry cap)",
             t["DEMO-1001"].status == TaskStatus.FAILED.value
             and t["DEMO-1001"].attempt_count == 3)
    r.expect("exactly one delivered message", n_messages(db, "SENT") == 1)
    r.expect("failure surfaced to merchant (run not COMPLETED silently)",
             outcomes.goal_metrics(db, RECOVER, run.id)["funnel"]["failed"] == 1)


def crash_and_restart(db: Session, r: Result) -> None:
    w = worker()
    run = w.start_run(db, RECOVER, actor=MERCHANT)
    r.run_ids.append(run.id)
    t = tasks(db, run)
    approval.approve(db, t["DEMO-1001"].id, MERCHANT)
    approval.approve(db, t["DEMO-1002"].id, MERCHANT)
    # Process A: delivers DEMO-1001 but dies before marking it SENT,
    # and dies while DEMO-1002 is SENDING (before delivery).
    SimulatedMessagingTool(failure_rate=0).send(db, t["DEMO-1001"])
    t["DEMO-1001"].status = TaskStatus.SENDING.value
    t["DEMO-1002"].status = TaskStatus.SENDING.value
    db.commit()
    r.notes.append("Simulated crash: DEMO-1001 delivered-but-unmarked, DEMO-1002 mid-send.")

    # Process B: fresh worker + fresh tool (what app startup does).
    summary = worker().recover_interrupted(db)
    r.notes.append(f"recover_interrupted(): {summary}")
    r.expect("2 interrupted tasks recovered", summary["tasks_recovered"] == 2)
    r.expect("DEMO-1001 not re-sent (idempotency key)",
             summary["execution"].get("deduplicated") == 1)
    r.expect("DEMO-1002 sent once", summary["execution"].get("sent") == 1)
    r.expect("exactly 2 messages exist", n_messages(db) == 2)
    db.refresh(t["DEMO-1006"])
    r.expect("unapproved DEMO-1006 left waiting for the human",
             t["DEMO-1006"].status == TaskStatus.AWAITING_APPROVAL.value)
    r.expect("second recovery is a no-op", worker().recover_interrupted(db)["execution"] == {})


def pause_resume(db: Session, r: Result) -> None:
    w = worker()
    run = w.start_run(db, RECOVER, actor=MERCHANT)
    r.run_ids.append(run.id)
    t = tasks(db, run)
    approval.approve(db, t["DEMO-1001"].id, MERCHANT)
    w.pause(db, run.id, MERCHANT)
    r.expect("paused run sends nothing", w.execute_approved(db, run.id) == {})
    r.expect("no message while paused", n_messages(db) == 0)
    w.resume(db, run.id, MERCHANT)
    r.expect("after resume the approved message is sent once", n_messages(db) == 1)


def unauthorised_action(db: Session, r: Result) -> None:
    w = worker()
    run = w.start_run(db, RECOVER, actor=MERCHANT)
    r.run_ids.append(run.id)
    t = tasks(db, run)
    task = t["DEMO-1001"]
    try:
        SimulatedMessagingTool(failure_rate=0).send(db, task)
        blocked = False
    except NotApprovedError:
        blocked = True
    db.commit()
    r.expect("tool refuses an unapproved task", blocked)

    task.status = TaskStatus.APPROVED.value  # a bug sets the status but no approval record
    db.commit()
    r.expect("status APPROVED without approver is not sendable",
             w.execute_approved(db, run.id) == {"not_sendable": 1})
    task.status = TaskStatus.AWAITING_APPROVAL.value
    db.commit()

    try:
        approval.approve(db, task.id, MERCHANT,
                         edited_text="Hi Rahul! Extra 20% discount today only, hurry!")
        rejected = False
    except MessageValidationError as exc:
        rejected = True
        r.notes.append(f"Guardrails on merchant edit: {exc.violations}")
    r.expect("edit with invented discount + urgency rejected", rejected)
    r.expect("no message sent", n_messages(db) == 0)


def missing_and_contradictory(db: Session, r: Result) -> None:
    w = worker()
    run = w.start_run(db, RECOVER, actor=MERCHANT)
    r.run_ids.append(run.id)
    t = tasks(db, run)
    codes = {k: v.eligibility.get("code") for k, v in sorted(t.items())}
    r.notes.append("Eligibility per customer: " + json.dumps(codes))
    expected = {
        "DEMO-1003": "STALE_PRICE", "DEMO-1004": "ITEM_UNAVAILABLE", "DEMO-1005": "NO_CONSENT",
        "DEMO-1008": "FOLLOWUP_COOLDOWN", "DEMO-1009": "CONTRADICTORY_DATA",
        "DEMO-1010": "NO_CONTACT", "DEMO-1011": "CART_TOO_RECENT",
    }
    for ref, code in expected.items():
        r.expect(f"{ref} skipped as {code}", codes.get(ref) == code)
    msg = t["DEMO-1006"].message_text or ""
    r.notes.append(f"DEMO-1006 (no name, no history) draft: \"{msg}\"")
    r.expect("no invented name for DEMO-1006", msg.startswith("Hi!"))


def llm_unavailable(db: Session, r: Result) -> None:
    s = get_settings()
    model = s.growth_llm_primary or "groq:llama-3.1-8b-instant"
    gen = FallbackChainGenerator([LLMGenerator(model, timeout_seconds=5), TemplateGenerator()])
    w = worker(generator=gen)
    run = w.start_run(db, RECOVER, actor=MERCHANT)
    r.run_ids.append(run.id)
    t = tasks(db, run)
    drafted = [v for v in t.values() if v.status == TaskStatus.AWAITING_APPROVAL.value]
    r.expect("all 3 eligible customers still drafted", len(drafted) == 3)
    by = {v.generated_by for v in drafted}
    trail = drafted[0].recommendation.get("generation_trail", [])
    r.notes.append(f"Model tried: {model}; generated_by={sorted(by)}")
    r.notes.append("First generation trail: " + json.dumps(trail)[:400])
    if by == {"FALLBACK_TEMPLATE"}:
        r.expect("LLM failure recorded and labelled template used",
                 trail and not trail[0]["ok"] and trail[-1]["generator"] == "FALLBACK_TEMPLATE")
    else:
        r.notes.append("LLM was reachable in this environment, so no fallback was needed.")
        r.expect("LLM drafts passed guardrails", all(v.message_text for v in drafted))


SCENARIOS: dict[str, tuple[str, str, Callable]] = {
    "happy_path": ("success", "Recover abandoned carts: draft, approve, edit, reject, send, "
                   "measure", happy_path),
    "price_changed": ("adverse", "Product price changes after approval", price_changed),
    "out_of_stock": ("adverse", "Item sells out after approval", out_of_stock),
    "tool_outage": ("adverse", "Messaging tool unavailable: retry, backoff, cap",
                    tool_outage),
    "crash_and_restart": ("adverse", "Process crashes mid-send; restart resumes without "
                          "duplicates", crash_and_restart),
    "pause_resume": ("adverse", "Merchant pauses the worker, then resumes", pause_resume),
    "unauthorised_action": ("adverse", "Unapproved send, forged status, invented discount",
                            unauthorised_action),
    "missing_and_contradictory": ("adverse", "Missing, stale and contradictory customer data",
                                  missing_and_contradictory),
    "llm_unavailable": ("adverse", "LLM provider unavailable: fallback chain", llm_unavailable),
}


# ------------------------------------------------------------- runner
def _snapshot(db: Session) -> dict:
    return {p.sku: (p.price_paise, p.stock_quantity) for p in db.scalars(select(Product))}


def _restore(db: Session, snap: dict) -> None:
    for p in db.scalars(select(Product)):
        if p.sku in snap and (p.price_paise, p.stock_quantity) != snap[p.sku]:
            p.price_paise, p.stock_quantity = snap[p.sku]
    db.commit()


def _trace(db: Session, run_ids: list, started: datetime) -> list[dict]:
    evs = db.scalars(
        select(WorkerEvent)
        .where((WorkerEvent.run_id.in_(run_ids)) | (WorkerEvent.created_at >= started))
        .order_by(WorkerEvent.created_at)
    ).all()
    refs = {t.id: t.customer.external_ref for t in db.scalars(
        select(WorkerTask).where(WorkerTask.run_id.in_(run_ids)))}
    out = []
    for e in evs:
        if e.event_type == "CANDIDATE_EVALUATED":
            continue  # summarised by TASK_CREATED / TASK_SKIPPED
        out.append({
            "t_ms": int((e.created_at - started).total_seconds() * 1000),
            "event": e.event_type, "level": e.level, "actor": e.actor,
            "customer": refs.get(e.task_id), "message": e.message, "data": e.data,
        })
    return out


def write_md(r: Result, trace: list[dict]) -> None:
    lines = [f"# Trace: {r.title}", "",
             f"Scenario `{r.name}` ({r.kind}). Generated by `python -m scripts.run_scenarios "
             f"{r.name}`. All customers and messages are SYNTHETIC.", "",
             f"**Result: {'PASS' if r.passed else 'FAIL'}**", "", "## Checks", ""]
    lines += [f"- {'✅' if ok else '❌'} {label}" for label, ok in r.checks]
    if r.notes:
        lines += ["", "## Notes", ""] + [f"- {n}" for n in r.notes]
    lines += ["", "## Event timeline", "", "| +ms | Event | Level | Actor | Customer | Message |",
              "|---:|---|---|---|---|---|"]
    for e in trace:
        msg = (e["message"] or "").replace("|", "\\|")
        lines.append(f"| {e['t_ms']} | `{e['event']}` | {e['level']} | {e['actor']} "
                     f"| {e['customer'] or ''} | {msg} |")
    (TRACES / f"{r.name}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(selected: list[str]) -> int:
    if SessionLocal is None:
        raise SystemExit("DATABASE_URL is not configured.")
    db = SessionLocal()
    if not db.scalar(select(func.count()).select_from(Product)):
        raise SystemExit("Catalog is empty. Run: python -m scripts.seed_products")
    TRACES.mkdir(parents=True, exist_ok=True)
    EVAL.mkdir(parents=True, exist_ok=True)

    names = selected or list(SCENARIOS)
    results, all_traces = [], {}
    snap = _snapshot(db)
    for name in names:
        kind, title, fn = SCENARIOS[name]
        seed_growth_demo.reset(db)
        seed_growth_demo.seed(db)
        r = Result(name, title, kind)
        started = datetime.now(timezone.utc)
        try:
            fn(db, r)
        except Exception as exc:  # a crash is a failed scenario, not a crashed runner
            db.rollback()
            r.expect(f"scenario raised {type(exc).__name__}: {exc}", False)
        trace = _trace(db, r.run_ids, started)
        all_traces[name] = trace
        write_md(r, trace)
        _restore(db, snap)
        results.append(r)
        print(f"{'PASS' if r.passed else 'FAIL'}  {name}  "
              f"({sum(ok for _, ok in r.checks)}/{len(r.checks)} checks)")

    (TRACES / "traces.json").write_text(
        json.dumps(all_traces, indent=2, default=str), encoding="utf-8"
    )
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = ["# Scenario results", "",
             f"Generated {stamp} by `python -m scripts.run_scenarios`.", "",
             "| Scenario | Type | Result | Checks | Trace |", "|---|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r.title} | {r.kind} | {'PASS' if r.passed else 'FAIL'} | "
                     f"{sum(ok for _, ok in r.checks)}/{len(r.checks)} | "
                     f"[{r.name}](../traces/{r.name}.md) |")
    (EVAL / "scenario_results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    seed_growth_demo.reset(db)
    seed_growth_demo.seed(db)
    db.close()
    return 0 if all(r.passed for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))