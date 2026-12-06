"""Part 3 tests: guardrails, generator, approval workflow, worker state machine.

Real Postgres test DB, real seed data. The only fakes are tiny generator
classes used to prove the worker handles a bad / crashing generator.
"""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from app.models.growth import (
    FollowUpHistory,
    GrowthGoal,
    OutboundMessage,
    RunStatus,
    TaskStatus,
    WorkerEvent,
    WorkerTask,
)
from app.services.growth import approval, events, memory
from app.services.growth.approval import (
    InvalidTransition,
    MessageValidationError,
    TaskNotFound,
)
from app.services.growth.generator import FALLBACK_NAME, GeneratedMessage
from app.services.growth.guardrails import validate_message
from app.services.growth.messaging_tool import SimulatedMessagingTool
from app.services.growth.worker import GrowthWorker
from scripts.seed_growth_demo import seed
from tests.growth_helpers import make_catalog, make_task

RECOVER = GrowthGoal.RECOVER_ABANDONED_CARTS.value
REPEAT = GrowthGoal.INCREASE_REPEAT_PURCHASES.value
ACTOR = "merchant:test"


# ------------------------------- helpers -------------------------------------
@pytest.fixture()
def world(db_session):
    make_catalog(db_session)
    seed(db_session)
    return db_session


def mk_worker(fail_first=None, retry_base_seconds=30, generator=None):
    tool = SimulatedMessagingTool(failure_rate=0, fail_first=fail_first)
    return GrowthWorker(generator=generator, tool=tool, retry_base_seconds=retry_base_seconds)


def task_map(db, run):
    rows = db.scalars(select(WorkerTask).where(WorkerTask.run_id == run.id)).all()
    return {t.customer.external_ref: t for t in rows}


def count(db, model):
    return db.scalar(select(func.count()).select_from(model))


def event_types(db):
    return {e.event_type for e in db.scalars(select(WorkerEvent)).all()}


def started(db, worker=None, goal=RECOVER):
    worker = worker or mk_worker()
    run = worker.start_run(db, goal)
    return worker, run, task_map(db, run)


# ------------------------------ guardrails -----------------------------------
CTX = {
    "abandoned_cart": {
        "total_paise": 250000,
        "items": [
            {"live_price_paise": 150000, "snapshot_price_paise": 150000, "quantity": 1},
            {"live_price_paise": 100000, "snapshot_price_paise": 100000, "quantity": 1},
        ],
    }
}


def test_guardrail_accepts_real_amounts():
    assert validate_message("Your cart total is ₹2,500. Still available!", CTX) == []
    assert validate_message("The first item is ₹1,500.", CTX) == []


def test_guardrail_rejects_unknown_amount():
    assert "UNKNOWN_PRICE_AMOUNT" in validate_message("Total ₹2,501.", CTX)


@pytest.mark.parametrize(
    "text,code",
    [
        ("Get 10% off today", "UNSUPPORTED_DISCOUNT_CLAIM"),
        ("Use our coupon now", "UNSUPPORTED_DISCOUNT_CLAIM"),
        ("Enjoy free delivery", "UNSUPPORTED_DISCOUNT_CLAIM"),
        ("Hurry, last chance!", "UNSUPPORTED_SCARCITY_CLAIM"),
        ("Only 2 left in stock", "UNSUPPORTED_SCARCITY_CLAIM"),
    ],
)
def test_guardrail_rejects_unsupported_claims(text, code):
    assert code in validate_message(text, CTX)


def test_guardrail_rejects_empty_and_too_long():
    assert validate_message("   ", CTX) == ["EMPTY_MESSAGE"]
    assert "TOO_LONG" in validate_message("a" * 700, CTX)


# ------------------------------ generator ------------------------------------
def test_template_message_uses_only_real_facts(world):
    _, _, tasks = started(world)
    t = tasks["DEMO-1001"]
    assert t.generated_by == FALLBACK_NAME
    assert t.message_text.startswith("Hi Rahul!")
    names = [i["name"] for i in t.context_snapshot["abandoned_cart"]["items"]]
    assert all(n in t.message_text for n in names)
    assert validate_message(t.message_text, t.context_snapshot) == []
    assert t.recommendation["discount"] is None
    assert t.reason


def test_missing_name_is_not_invented(world):
    _, _, tasks = started(world)
    t = tasks["DEMO-1006"]
    assert t.message_text.startswith("Hi!")
    assert "None" not in t.message_text


def test_repeat_purchase_goal_message(world):
    _, run, tasks = started(world, goal=REPEAT)
    awaiting = [r for r, t in tasks.items() if t.status == TaskStatus.AWAITING_APPROVAL.value]
    assert awaiting == ["DEMO-1007"]
    assert "95 days" in tasks["DEMO-1007"].message_text


# --------------------------- run + drafting ----------------------------------
def test_start_run_drafts_only_eligible_and_records_skips(world):
    _, run, tasks = started(world)
    awaiting = {r for r, t in tasks.items() if t.status == TaskStatus.AWAITING_APPROVAL.value}
    skipped = {r for r, t in tasks.items() if t.status == TaskStatus.SKIPPED.value}
    assert awaiting == {"DEMO-1001", "DEMO-1002", "DEMO-1006"}
    assert len(skipped) == 7
    assert tasks["DEMO-1003"].eligibility["code"] == "STALE_PRICE"
    assert tasks["DEMO-1005"].eligibility["code"] == "NO_CONSENT"
    assert tasks["DEMO-1009"].eligibility["code"] == "CONTRADICTORY_DATA"
    assert all(t.reason for t in tasks.values() if t.status == TaskStatus.SKIPPED.value)
    assert run.status == RunStatus.AWAITING_APPROVAL.value
    assert run.summary == {"AWAITING_APPROVAL": 3, "SKIPPED": 7}
    assert run.llm_mode == FALLBACK_NAME


def test_process_run_is_idempotent(world):
    worker, run, _ = started(world)
    before = count(world, WorkerTask)
    worker.process_run(world, run.id)
    worker.process_run(world, run.id)
    assert count(world, WorkerTask) == before


def test_second_run_does_not_duplicate_opportunity(world):
    worker, _, _ = started(world)
    run2 = worker.start_run(world, RECOVER)
    t = task_map(world, run2)["DEMO-1001"]
    assert t.status == TaskStatus.SKIPPED.value
    assert t.eligibility["code"] == "ACTIVE_TASK_EXISTS"


# ------------------------- nothing sent without approval ---------------------
def test_nothing_is_sent_without_approval(world):
    worker, run, _ = started(world)
    assert worker.execute_approved(world, run.id) == {}
    assert count(world, OutboundMessage) == 0


def test_approved_status_without_approval_record_is_not_sent(world):
    worker = mk_worker()
    c = world.scalars(select(WorkerTask.id)).first()  # no tasks yet
    assert c is None
    from app.models.growth import Customer

    cust = world.scalars(select(Customer)).first()
    make_task(world, cust, status=TaskStatus.APPROVED.value, approved=False)
    assert worker.execute_approved(world) == {"not_sendable": 1}
    assert count(world, OutboundMessage) == 0


# ------------------------------ approve + send -------------------------------
def test_approve_and_send_end_to_end(world):
    worker, run, tasks = started(world)
    t = tasks["DEMO-1001"]
    approval.approve(world, t.id, ACTOR)
    assert worker.execute_approved(world, run.id) == {"sent": 1}
    world.refresh(t)
    assert t.status == TaskStatus.SENT.value
    assert t.decided_by == ACTOR and t.decided_at is not None
    msg = world.scalars(select(OutboundMessage)).one()
    assert msg.recipient_id == "DEMO-1001" and msg.is_simulated is True
    fu = world.scalars(
        select(FollowUpHistory).where(FollowUpHistory.customer_id == t.customer_id)
    ).all()
    assert len(fu) == 1
    assert memory.recall_all(world, t.customer_id)["last_followup"]["simulated"] is True
    # The other two eligible customers were NOT approved, so nothing went to them.
    assert world.scalars(select(OutboundMessage.recipient_id)).all() == ["DEMO-1001"]


def test_executing_twice_never_sends_twice(world):
    worker, run, tasks = started(world)
    approval.approve(world, tasks["DEMO-1001"].id, ACTOR)
    worker.execute_approved(world, run.id)
    assert worker.execute_approved(world, run.id) == {}
    assert count(world, OutboundMessage) == 1


def test_run_completes_when_everything_is_resolved(world):
    worker, run, tasks = started(world)
    approval.approve(world, tasks["DEMO-1001"].id, ACTOR)
    approval.reject(world, tasks["DEMO-1002"].id, ACTOR, "not now")
    approval.reject(world, tasks["DEMO-1006"].id, ACTOR)
    worker.execute_approved(world, run.id)
    world.refresh(run)
    assert run.status == RunStatus.COMPLETED.value
    assert "RUN_COMPLETED" in event_types(world)


# ------------------------------ approval rules -------------------------------
def test_reject_prevents_send_and_is_remembered(world):
    worker, run, tasks = started(world)
    t = tasks["DEMO-1001"]
    approval.reject(world, t.id, ACTOR, "wrong tone")
    assert worker.execute_approved(world, run.id) == {}
    assert count(world, OutboundMessage) == 0
    assert memory.recall_all(world, t.customer_id)["last_rejection"]["reason"] == "wrong tone"
    assert "TASK_REJECTED" in event_types(world)


def test_cannot_approve_twice_or_unknown_task(world):
    _, _, tasks = started(world)
    t = tasks["DEMO-1001"]
    approval.approve(world, t.id, ACTOR)
    with pytest.raises(InvalidTransition):
        approval.approve(world, t.id, ACTOR)
    with pytest.raises(TaskNotFound):
        approval.approve(world, uuid4(), ACTOR)


def test_cannot_approve_a_skipped_task(world):
    _, _, tasks = started(world)
    with pytest.raises(InvalidTransition):
        approval.approve(world, tasks["DEMO-1005"].id, ACTOR)


def test_edit_then_approve_sends_edited_text_and_keeps_original(world):
    worker, run, tasks = started(world)
    t = tasks["DEMO-1001"]
    original = t.original_message_text
    new_text = "Hi Rahul, your wedding picks are still waiting for you."
    approval.approve(world, t.id, ACTOR, edited_text=new_text)
    worker.execute_approved(world, run.id)
    world.refresh(t)
    assert t.message_text == new_text and t.original_message_text == original
    assert world.scalars(select(OutboundMessage.body)).one() == new_text
    assert "MESSAGE_EDITED" in event_types(world)


@pytest.mark.parametrize(
    "bad,code",
    [
        ("Hi Rahul, enjoy 20% off!", "UNSUPPORTED_DISCOUNT_CLAIM"),
        ("Hi Rahul, now only ₹1.", "UNKNOWN_PRICE_AMOUNT"),
    ],
)
def test_edit_violating_guardrails_is_rejected_and_audited(world, bad, code):
    _, _, tasks = started(world)
    t = tasks["DEMO-1001"]
    before = t.message_text
    with pytest.raises(MessageValidationError) as exc:
        approval.approve(world, t.id, ACTOR, edited_text=bad)
    assert code in exc.value.violations
    world.refresh(t)
    assert t.status == TaskStatus.AWAITING_APPROVAL.value
    assert t.message_text == before and t.decided_by is None
    assert "MESSAGE_EDITED" in event_types(world)  # the rejected attempt is logged


def test_edit_without_approving_keeps_task_pending(world):
    _, _, tasks = started(world)
    t = tasks["DEMO-1002"]
    approval.edit_message(world, t.id, ACTOR, "Hi Priya, your festive picks are waiting.")
    world.refresh(t)
    assert t.status == TaskStatus.AWAITING_APPROVAL.value
    assert t.message_text == "Hi Priya, your festive picks are waiting."


def test_bulk_approve_reports_each_result(world):
    _, _, tasks = started(world)
    ids = [tasks["DEMO-1001"].id, tasks["DEMO-1002"].id, uuid4(), tasks["DEMO-1005"].id]
    res = approval.approve_many(world, ids, ACTOR)
    assert [r.ok for r in res] == [True, True, False, False]
    assert res[2].error == "TASK_NOT_FOUND"
    assert tasks["DEMO-1006"].status == TaskStatus.AWAITING_APPROVAL.value


# ------------------------------ stale information ----------------------------
def test_price_change_after_approval_blocks_send(world):
    worker, run, tasks = started(world)
    t = tasks["DEMO-1001"]
    approval.approve(world, t.id, ACTOR)
    t.abandoned_cart.items[0].product.price_paise += 5000
    assert worker.execute_approved(world, run.id) == {"stale": 1}
    world.refresh(t)
    assert t.status == TaskStatus.STALE.value and "price changed" in t.last_error
    assert count(world, OutboundMessage) == 0
    assert "STALE_DETECTED" in event_types(world)


def test_out_of_stock_after_approval_blocks_send(world):
    worker, run, tasks = started(world)
    t = tasks["DEMO-1001"]
    approval.approve(world, t.id, ACTOR)
    t.abandoned_cart.items[0].product.stock_quantity = 0
    assert worker.execute_approved(world, run.id) == {"stale": 1}
    assert count(world, OutboundMessage) == 0


def test_consent_revoked_after_approval_blocks_send(world):
    worker, run, tasks = started(world)
    t = tasks["DEMO-1001"]
    approval.approve(world, t.id, ACTOR)
    t.customer.messaging_consent = False
    assert worker.execute_approved(world, run.id) == {"failed": 1}
    world.refresh(t)
    assert t.status == TaskStatus.FAILED.value and "NO_CONSENT" in t.last_error
    assert count(world, OutboundMessage) == 0


# ------------------------------ retry ----------------------------------------
def test_temporary_failure_retries_with_backoff_then_sends_once(world):
    worker = mk_worker(fail_first={"DEMO-1001": 1}, retry_base_seconds=30)
    _, run, tasks = started(world, worker)
    t = tasks["DEMO-1001"]
    approval.approve(world, t.id, ACTOR)

    assert worker.execute_approved(world, run.id) == {"retrying": 1}
    world.refresh(t)
    assert t.status == TaskStatus.RETRYING.value and t.attempt_count == 1
    assert t.next_retry_at is not None

    assert worker.execute_approved(world, run.id) == {"retry_not_due": 1}  # backoff respected

    later = datetime.now(timezone.utc) + timedelta(hours=1)
    assert worker.execute_approved(world, run.id, now=later) == {"sent": 1}
    world.refresh(t)
    assert t.status == TaskStatus.SENT.value and t.attempt_count == 2
    msgs = world.scalars(select(OutboundMessage)).all()
    assert len(msgs) == 1 and msgs[0].status == "SENT" and msgs[0].attempt == 2
    assert "SEND_RETRY_SCHEDULED" in event_types(world)


def test_retries_are_capped_then_task_fails(world):
    worker = mk_worker(fail_first={"DEMO-1001": 50}, retry_base_seconds=30)
    _, run, tasks = started(world, worker)
    t = tasks["DEMO-1001"]
    approval.approve(world, t.id, ACTOR)
    base = datetime.now(timezone.utc)
    outcomes = []
    for i in range(1, t.max_attempts + 1):
        outcomes.append(worker.execute_approved(world, run.id, now=base + timedelta(hours=i)))
    world.refresh(t)
    assert outcomes[-1] == {"failed": 1}
    assert t.status == TaskStatus.FAILED.value and t.attempt_count == t.max_attempts
    assert world.scalars(select(OutboundMessage.status)).all() == ["FAILED"]
    # A failed task is final: more executions do nothing.
    assert worker.execute_approved(world, run.id, now=base + timedelta(days=1)) == {}


# ------------------------------ pause / resume -------------------------------
def test_pause_stops_sending_and_resume_continues(world):
    worker, run, tasks = started(world)
    approval.approve(world, tasks["DEMO-1001"].id, ACTOR)

    worker.pause(world, run.id)
    world.refresh(run)
    assert run.status == RunStatus.PAUSED.value
    assert worker.execute_approved(world, run.id) == {}
    assert count(world, OutboundMessage) == 0

    worker.resume(world, run.id)
    assert count(world, OutboundMessage) == 1
    types = event_types(world)
    assert {"RUN_PAUSED", "RUN_RESUMED"} <= types


def test_cannot_resume_a_run_that_is_not_paused(world):
    worker, run, _ = started(world)
    with pytest.raises(ValueError):
        worker.resume(world, run.id)


# ------------------------------ restart recovery -----------------------------
def test_restart_scenario_no_duplicates_and_pending_untouched(world):
    # Run 1: two approved (one fails once), one left pending.
    worker1 = mk_worker(fail_first={"DEMO-1002": 1}, retry_base_seconds=0)
    _, run, tasks = started(world, worker1)
    approval.approve(world, tasks["DEMO-1001"].id, ACTOR)
    approval.approve(world, tasks["DEMO-1002"].id, ACTOR)
    assert worker1.execute_approved(world, run.id) == {"sent": 1, "retrying": 1}

    # "Restart": brand-new worker + tool, same database.
    worker2 = mk_worker(retry_base_seconds=0)
    result = worker2.recover_interrupted(world)
    assert result["execution"] == {"sent": 1}

    recipients = sorted(world.scalars(select(OutboundMessage.recipient_id)).all())
    assert recipients == ["DEMO-1001", "DEMO-1002"]  # exactly one each
    pending = tasks["DEMO-1006"]
    world.refresh(pending)
    assert pending.status == TaskStatus.AWAITING_APPROVAL.value

    # Recovering again changes nothing.
    assert worker2.recover_interrupted(world)["execution"] == {}
    assert count(world, OutboundMessage) == 2


def test_crash_mid_send_is_recovered(world):
    worker, run, tasks = started(world)
    t = tasks["DEMO-1001"]
    approval.approve(world, t.id, ACTOR)
    t.status = TaskStatus.SENDING.value  # process died here
    world.commit()

    result = mk_worker().recover_interrupted(world)
    assert result["tasks_recovered"] == 1 and result["execution"] == {"sent": 1}
    world.refresh(t)
    assert t.status == TaskStatus.SENT.value
    assert count(world, OutboundMessage) == 1
    assert "RUN_RECOVERED" in event_types(world)


def test_crash_after_delivery_does_not_resend(world):
    worker, run, tasks = started(world)
    t = tasks["DEMO-1001"]
    approval.approve(world, t.id, ACTOR)
    SimulatedMessagingTool(failure_rate=0).send(world, t)  # delivered...
    t.status = TaskStatus.SENDING.value  # ...but crashed before marking SENT
    world.commit()

    result = mk_worker().recover_interrupted(world)
    assert result["execution"] == {"deduplicated": 1}
    world.refresh(t)
    assert t.status == TaskStatus.SENT.value
    assert count(world, OutboundMessage) == 1
    assert "SEND_DEDUPLICATED" in event_types(world)


# ------------------------------ generator problems ---------------------------
class BadDiscountGenerator:
    name = "fake-llm"

    def generate(self, goal, context, eligibility):
        return GeneratedMessage(
            text="Hi! Get 50% off your cart today!",
            generated_by=self.name,
            latency_ms=1,
            reason="x",
            recommendation={},
        )


class CrashingGenerator:
    name = "crashing-llm"

    def generate(self, goal, context, eligibility):
        raise RuntimeError("model unavailable")


def test_generator_output_violating_guardrails_falls_back_to_labelled_template(world):
    worker = mk_worker(generator=BadDiscountGenerator())
    _, run, tasks = started(world, worker)
    t = tasks["DEMO-1001"]
    assert run.llm_mode == "fake-llm"
    assert t.generated_by == FALLBACK_NAME  # honestly labelled, not "fake-llm"
    assert "50%" not in t.message_text
    warn = [
        e
        for e in world.scalars(select(WorkerEvent)).all()
        if e.event_type == "MESSAGE_DRAFTED" and e.level == "WARN"
    ]
    assert warn and "UNSUPPORTED_DISCOUNT_CLAIM" in warn[0].data["violations"]


def test_generator_crash_fails_task_but_not_the_run(world):
    worker = mk_worker(generator=CrashingGenerator())
    _, run, tasks = started(world, worker)
    eligible = ("DEMO-1001", "DEMO-1002", "DEMO-1006")
    assert all(tasks[r].status == TaskStatus.FAILED.value for r in eligible)
    assert all("GENERATION_FAILED" in tasks[r].last_error for r in eligible)
    assert tasks["DEMO-1005"].status == TaskStatus.SKIPPED.value  # run carried on
    assert count(world, OutboundMessage) == 0