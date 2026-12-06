"""Part 2 tests: eligibility rules, context retrieval, memory, simulated messaging.

Real Postgres test DB, real seed data. Nothing in the logic under test is mocked.
"""

import json
import random
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import func, select

from app.models.growth import (
    Customer,
    GrowthGoal,
    OutboundMessage,
    TaskStatus,
    WorkerEvent,
)
from app.services.growth import eligibility, memory
from app.services.growth.context import build_context
from app.services.growth.messaging_tool import (
    NotApprovedError,
    SimulatedMessagingTool,
    idempotency_key,
)
from scripts.seed_growth_demo import seed
from tests.growth_helpers import make_catalog, make_task

RECOVER = GrowthGoal.RECOVER_ABANDONED_CARTS.value
REPEAT = GrowthGoal.INCREASE_REPEAT_PURCHASES.value


@pytest.fixture()
def world(db_session):
    make_catalog(db_session)
    seed(db_session)
    customers = {c.external_ref: c for c in db_session.scalars(select(Customer)).all()}
    return db_session, customers


def _eval(db, c, goal=RECOVER):
    cart = eligibility.latest_open_cart(c) if goal == RECOVER else None
    return eligibility.evaluate(db, c, cart, goal)


# ----------------------------- eligibility -----------------------------------
@pytest.mark.parametrize(
    "ref,eligible,code",
    [
        ("DEMO-1001", True, "ELIGIBLE"),
        ("DEMO-1002", True, "ELIGIBLE"),  # old follow-up is outside cooldown
        ("DEMO-1003", False, "STALE_PRICE"),
        ("DEMO-1004", False, "ITEM_UNAVAILABLE"),
        ("DEMO-1005", False, "NO_CONSENT"),
        ("DEMO-1006", True, "ELIGIBLE"),  # missing name is a warning, not a block
        ("DEMO-1008", False, "FOLLOWUP_COOLDOWN"),
        ("DEMO-1009", False, "CONTRADICTORY_DATA"),
        ("DEMO-1010", False, "NO_CONTACT"),
        ("DEMO-1011", False, "CART_TOO_RECENT"),
    ],
)
def test_recover_goal_rules(world, ref, eligible, code):
    db, cs = world
    r = _eval(db, cs[ref])
    assert r.eligible is eligible
    assert r.code == code


def test_every_rule_is_reported_not_just_first_failure(world):
    db, cs = world
    r = _eval(db, cs["DEMO-1008"])
    assert {c.rule for c in r.checks} >= {"NO_CONSENT", "NO_CONTACT", "FOLLOWUP_COOLDOWN"}
    assert all(c.detail for c in r.checks)


def test_missing_name_surfaces_as_warning(world):
    db, cs = world
    assert "MISSING_NAME" in _eval(db, cs["DEMO-1006"]).warnings


def test_repeat_goal_only_picks_long_inactive_customers(world):
    db, cs = world
    results = {
        ref: eligibility.evaluate(db, c, None, REPEAT).eligible
        for c, _ in eligibility.find_candidates(db, REPEAT)
        for ref in [c.external_ref]
    }
    assert results["DEMO-1007"] is True
    assert [r for r, ok in results.items() if ok] == ["DEMO-1007"]


def test_recover_goal_needs_an_open_cart(world):
    db, cs = world
    r = eligibility.evaluate(db, cs["DEMO-1007"], None, RECOVER)
    assert not r.eligible and r.code == "NO_OPEN_CART"


def test_find_candidates_recover(world):
    db, _ = world
    refs = {c.external_ref for c, cart in eligibility.find_candidates(db, RECOVER)}
    assert refs == {f"DEMO-{n}" for n in (1001, 1002, 1003, 1004, 1005, 1006, 1008, 1009, 1010, 1011)}
    assert "DEMO-1007" not in refs


def test_latest_open_cart_ignores_recovered(world):
    _, cs = world
    cart = eligibility.latest_open_cart(cs["DEMO-1002"])
    assert cart.status == "OPEN" and len(cs["DEMO-1002"].abandoned_carts) == 2


def test_in_progress_task_blocks_duplicate_opportunity(world):
    db, cs = world
    cart = eligibility.latest_open_cart(cs["DEMO-1001"])
    make_task(db, cs["DEMO-1001"], cart, status=TaskStatus.AWAITING_APPROVAL.value, approved=False)
    r = _eval(db, cs["DEMO-1001"])
    assert not r.eligible and r.code == "ACTIVE_TASK_EXISTS"


def test_finished_task_does_not_block(world):
    db, cs = world
    cart = eligibility.latest_open_cart(cs["DEMO-1001"])
    make_task(db, cs["DEMO-1001"], cart, status=TaskStatus.REJECTED.value)
    assert "ACTIVE_TASK_EXISTS" not in {c.rule for c in _eval(db, cs["DEMO-1001"]).failed}


def test_price_change_is_detected_against_live_product(world):
    db, cs = world
    cart = eligibility.latest_open_cart(cs["DEMO-1001"])
    assert eligibility.cart_freshness(cart)["fresh"] is True
    cart.items[0].product.price_paise += 5000  # live price moves
    fr = eligibility.cart_freshness(cart)
    assert fr["fresh"] is False and len(fr["price_changed"]) == 1


def test_stock_change_is_detected_against_live_product(world):
    db, cs = world
    cart = eligibility.latest_open_cart(cs["DEMO-1001"])
    cart.items[0].product.stock_quantity = 0
    fr = eligibility.cart_freshness(cart)
    assert fr["fresh"] is False and len(fr["unavailable"]) == 1


def test_cooldown_expires(world):
    db, cs = world
    later = datetime.now(timezone.utc) + timedelta(days=10)
    cart = eligibility.latest_open_cart(cs["DEMO-1008"])
    r = eligibility.evaluate(db, cs["DEMO-1008"], cart, RECOVER, now=later)
    assert "FOLLOWUP_COOLDOWN" not in {c.rule for c in r.failed}


# ------------------------------- context -------------------------------------
def test_context_uses_only_real_history(world):
    db, cs = world
    c = cs["DEMO-1001"]
    ctx = build_context(db, c, eligibility.latest_open_cart(c))
    assert ctx["purchases"]["order_count"] == 2
    assert ctx["purchases"]["preferred_categories"] == {"FOOTWEAR": 1, "MAKEUP": 1, "ACCESSORY": 1}
    assert ctx["purchases"]["days_since_last_purchase"] == 35
    assert ctx["purchases"]["avg_days_between_orders"] == 45.0
    assert ctx["data_gaps"] == [] and ctx["contradictions"] == []
    cart_ctx = ctx["abandoned_cart"]
    assert cart_ctx["total_paise"] == sum(i["snapshot_price_paise"] * i["quantity"] for i in cart_ctx["items"])
    assert sorted(i["category"] for i in cart_ctx["items"]) == ["CLUTCH", "JEWELLERY"]
    json.dumps(ctx)  # must be JSON-serialisable (stored in JSONB)


def test_context_does_not_invent_missing_data(world):
    db, cs = world
    c = cs["DEMO-1006"]
    ctx = build_context(db, c, eligibility.latest_open_cart(c))
    codes = {g["code"] for g in ctx["data_gaps"]}
    assert {"MISSING_NAME", "NO_PURCHASE_HISTORY", "NO_PREFERENCE_DATA"} <= codes
    assert ctx["purchases"]["preferred_categories"] == {}
    assert ctx["purchases"]["avg_days_between_orders"] is None
    assert ctx["profile"]["name"] is None


def test_context_flags_missing_phone(world):
    db, cs = world
    c = cs["DEMO-1010"]
    ctx = build_context(db, c, eligibility.latest_open_cart(c))
    assert "MISSING_PHONE" in {g["code"] for g in ctx["data_gaps"]}


def test_context_flags_contradiction(world):
    db, cs = world
    c = cs["DEMO-1009"]
    ctx = build_context(db, c, eligibility.latest_open_cart(c))
    assert "CART_ITEM_ALREADY_PURCHASED" in {x["code"] for x in ctx["contradictions"]}


def test_context_exposes_price_drift_per_item(world):
    db, cs = world
    c = cs["DEMO-1003"]
    ctx = build_context(db, c, eligibility.latest_open_cart(c))
    assert ctx["abandoned_cart"]["freshness"]["fresh"] is False
    assert any(
        i["snapshot_price_paise"] != i["live_price_paise"] for i in ctx["abandoned_cart"]["items"]
    )


def test_context_includes_follow_up_history(world):
    db, cs = world
    c = cs["DEMO-1008"]
    ctx = build_context(db, c, eligibility.latest_open_cart(c))
    assert ctx["follow_ups"]["count"] == 1
    assert ctx["follow_ups"]["last_outcome"] == "NO_RESPONSE"


# -------------------------------- memory -------------------------------------
def test_memory_persists_and_overwrites(world):
    db, cs = world
    c = cs["DEMO-1001"]
    memory.remember(db, c.id, "last_outcome", {"outcome": "NO_RESPONSE"})
    memory.remember(db, c.id, "last_outcome", {"outcome": "PURCHASED"})
    assert memory.recall_all(db, c.id) == {"last_outcome": {"outcome": "PURCHASED"}}
    ctx = build_context(db, c, None)
    assert ctx["memory"]["last_outcome"]["outcome"] == "PURCHASED"


def test_memory_is_per_customer(world):
    db, cs = world
    memory.remember(db, cs["DEMO-1001"].id, "k", {"v": 1})
    assert memory.recall_all(db, cs["DEMO-1002"].id) == {}


# ---------------------------- messaging tool ---------------------------------
def test_refuses_unapproved_task(world):
    db, cs = world
    t = make_task(db, cs["DEMO-1001"], status=TaskStatus.AWAITING_APPROVAL.value, approved=False)
    with pytest.raises(NotApprovedError):
        SimulatedMessagingTool(failure_rate=0).send(db, t)
    assert db.scalar(select(func.count()).select_from(OutboundMessage)) == 0


def test_refuses_status_approved_but_no_approval_record(world):
    db, cs = world
    t = make_task(db, cs["DEMO-1001"], status=TaskStatus.APPROVED.value, approved=False)
    with pytest.raises(NotApprovedError):
        SimulatedMessagingTool(failure_rate=0).send(db, t)


def test_refuses_rejected_task(world):
    db, cs = world
    t = make_task(db, cs["DEMO-1001"], status=TaskStatus.REJECTED.value, approved=True)
    with pytest.raises(NotApprovedError):
        SimulatedMessagingTool(failure_rate=0).send(db, t)
    assert db.scalar(select(func.count()).select_from(OutboundMessage)) == 0


def test_approved_send_stores_message_and_recipient(world):
    db, cs = world
    t = make_task(db, cs["DEMO-1001"], message="Hi Rahul! Still interested?")
    res = SimulatedMessagingTool(failure_rate=0).send(db, t)
    assert res.ok and not res.deduplicated and res.message_id.startswith("SIM-")
    row = db.scalars(select(OutboundMessage)).one()
    assert row.status == "SENT" and row.is_simulated is True
    assert row.recipient_id == "DEMO-1001" and row.body == "Hi Rahul! Still interested?"
    assert row.idempotency_key == idempotency_key(t)


def test_duplicate_send_is_suppressed(world):
    db, cs = world
    t = make_task(db, cs["DEMO-1001"])
    tool = SimulatedMessagingTool(failure_rate=0)
    first = tool.send(db, t)
    second = tool.send(db, t)
    third = tool.send(db, t)
    assert first.ok and not first.deduplicated
    assert second.ok and second.deduplicated and third.deduplicated
    assert second.message_id == first.message_id
    assert db.scalar(select(func.count()).select_from(OutboundMessage)) == 1
    types = [e.event_type for e in db.scalars(select(WorkerEvent).order_by(WorkerEvent.created_at))]
    assert types.count("SEND_SUCCEEDED") == 1 and types.count("SEND_DEDUPLICATED") == 2


def test_transient_failure_then_retry_succeeds_with_single_message(world):
    db, cs = world
    t = make_task(db, cs["DEMO-1001"])
    tool = SimulatedMessagingTool(failure_rate=0, fail_first={"DEMO-1001": 2})
    r1, r2, r3 = tool.send(db, t), tool.send(db, t), tool.send(db, t)
    assert (r1.ok, r1.transient) == (False, True)
    assert (r2.ok, r2.transient) == (False, True)
    assert r3.ok and not r3.deduplicated
    rows = db.scalars(select(OutboundMessage)).all()
    assert len(rows) == 1 and rows[0].status == "SENT" and rows[0].attempt == 3


def test_failure_rate_is_configurable_and_seeded(world):
    db, cs = world
    t = make_task(db, cs["DEMO-1001"])
    always = SimulatedMessagingTool(failure_rate=1.0, rng=random.Random(1))
    assert always.send(db, t).ok is False
    never = SimulatedMessagingTool(failure_rate=0.0)
    assert never.send(db, t).ok is True


def test_send_time_consent_recheck_blocks_message(world):
    db, cs = world
    c = cs["DEMO-1001"]
    t = make_task(db, c)
    c.messaging_consent = False  # opted out after approval
    res = SimulatedMessagingTool(failure_rate=0).send(db, t)
    assert not res.ok and not res.transient and "NO_CONSENT" in res.error
    assert db.scalar(select(func.count()).select_from(OutboundMessage)) == 0


def test_send_blocked_when_no_phone(world):
    db, cs = world
    t = make_task(db, cs["DEMO-1010"])
    res = SimulatedMessagingTool(failure_rate=0).send(db, t)
    assert not res.ok and "MISSING_RECIPIENT" in res.error


def test_empty_message_is_not_sent(world):
    db, cs = world
    t = make_task(db, cs["DEMO-1001"], message="   ")
    res = SimulatedMessagingTool(failure_rate=0).send(db, t)
    assert not res.ok and "EMPTY_MESSAGE" in res.error


def test_every_send_attempt_is_logged(world):
    db, cs = world
    t = make_task(db, cs["DEMO-1001"])
    SimulatedMessagingTool(failure_rate=0, fail_first={"DEMO-1001": 1}).send(db, t)
    tool2 = SimulatedMessagingTool(failure_rate=0)
    tool2.send(db, t)
    types = [e.event_type for e in db.scalars(select(WorkerEvent).order_by(WorkerEvent.created_at))]
    assert types == ["SEND_ATTEMPTED", "SEND_FAILED", "SEND_ATTEMPTED", "SEND_SUCCEEDED"]