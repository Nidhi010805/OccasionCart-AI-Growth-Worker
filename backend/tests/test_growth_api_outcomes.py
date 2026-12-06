"""Part 5 tests: outcome attribution, metrics / Definition of Done, LLM
generators with fallback, and the merchant HTTP API.

No network: LLMs are replaced by tiny fake chat models that return what a
real provider would (an AIMessage-like object), raise, or hang.
"""

import time
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from sqlalchemy import func, select

from app.api.growth import runtime
from app.core.config import get_settings
from app.models.growth import (
    AbandonedCartStatus,
    GrowthGoal,
    OutboundMessage,
    TaskOutcome,
    TaskStatus,
    WorkerTask,
)
from app.services.growth import approval, memory, outcomes, simulate
from app.services.growth.generator import FALLBACK_NAME, TemplateGenerator
from app.services.growth.llm_generator import (
    FallbackChainGenerator,
    GenerationError,
    LLMGenerator,
    build_generator,
    fact_sheet,
    parse_model_output,
)
from app.services.growth.messaging_tool import SimulatedMessagingTool
from app.services.growth.worker import GrowthWorker
from scripts.seed_growth_demo import seed
from tests.growth_helpers import make_catalog

RECOVER = GrowthGoal.RECOVER_ABANDONED_CARTS.value
REPEAT = GrowthGoal.INCREASE_REPEAT_PURCHASES.value
ACTOR = "merchant:test"


@pytest.fixture()
def world(db_session):
    make_catalog(db_session)
    seed(db_session)
    return db_session


def mk_worker(generator=None, fail_first=None):
    return GrowthWorker(
        generator=generator,
        tool=SimulatedMessagingTool(failure_rate=0, fail_first=fail_first),
        retry_base_seconds=0,
    )


def tasks_by_ref(db, run):
    rows = db.scalars(select(WorkerTask).where(WorkerTask.run_id == run.id)).all()
    return {t.customer.external_ref: t for t in rows}


def send_one(db, ref="DEMO-1001", goal=RECOVER):
    worker = mk_worker()
    run = worker.start_run(db, goal)
    t = tasks_by_ref(db, run)[ref]
    approval.approve(db, t.id, ACTOR)
    worker.execute_approved(db, run.id)
    db.refresh(t)
    return worker, run, t


# ------------------------------ outcomes ------------------------------------
def test_sent_task_records_sent_at(world):
    _, _, t = send_one(world)
    assert t.status == TaskStatus.SENT.value and t.sent_at is not None


def test_purchase_of_cart_items_after_send_is_converted(world):
    _, _, t = send_one(world)
    order = simulate.purchase_cart(world, "DEMO-1001")
    assert outcomes.attribute_outcomes(world) == {"converted": 1}
    world.refresh(t)
    assert t.outcome == TaskOutcome.CONVERTED.value
    assert t.outcome_order_ref == order.order_ref
    assert t.outcome_value_paise == order.total_paise
    assert t.abandoned_cart.status == AbandonedCartStatus.RECOVERED.value
    assert memory.recall_all(world, t.customer_id)["last_outcome"]["outcome"] == "CONVERTED"


def test_unrelated_purchase_does_not_count_as_cart_recovery(world):
    _, _, t = send_one(world)
    from app.models.product import Product

    cart_skus = {i.product.sku for i in t.abandoned_cart.items}
    other = world.scalars(
        select(Product.sku).where(Product.sku.notin_(cart_skus), Product.stock_quantity > 0)
    ).first()
    simulate.purchase_products(world, "DEMO-1001", [other])
    assert outcomes.attribute_outcomes(world) == {"window_open": 1}
    world.refresh(t)
    assert t.outcome is None


def test_window_closing_without_purchase_is_no_conversion(world):
    _, _, t = send_one(world)
    later = datetime.now(timezone.utc) + timedelta(
        days=get_settings().growth_attribution_window_days + 1
    )
    assert outcomes.attribute_outcomes(world, now=later) == {"no_conversion": 1}
    world.refresh(t)
    assert t.outcome == TaskOutcome.NO_CONVERSION.value


def test_purchase_after_window_is_not_attributed(world):
    _, _, t = send_one(world)
    late = datetime.now(timezone.utc) + timedelta(
        days=get_settings().growth_attribution_window_days + 2
    )
    simulate.purchase_cart(world, "DEMO-1001", at=late)
    assert outcomes.attribute_outcomes(world, now=late) == {"no_conversion": 1}


def test_opt_out_after_send_wins(world):
    _, _, t = send_one(world)
    simulate.opt_out(world, "DEMO-1001")
    assert outcomes.attribute_outcomes(world) == {"opted_out": 1}
    world.refresh(t)
    assert t.outcome == TaskOutcome.OPTED_OUT.value


def test_attribution_is_idempotent(world):
    send_one(world)
    simulate.purchase_cart(world, "DEMO-1001")
    outcomes.attribute_outcomes(world)
    assert outcomes.attribute_outcomes(world) == {}


def test_repeat_goal_any_purchase_converts(world):
    _, _, t = send_one(world, "DEMO-1007", REPEAT)
    from app.models.product import Product

    sku = world.scalars(select(Product.sku).where(Product.stock_quantity > 0)).first()
    simulate.purchase_products(world, "DEMO-1007", [sku])
    assert outcomes.attribute_outcomes(world) == {"converted": 1}


def test_metrics_and_definition_of_done(world):
    worker = mk_worker()
    run = worker.start_run(world, RECOVER)
    t = tasks_by_ref(world, run)
    approval.approve(world, t["DEMO-1001"].id, ACTOR)
    approval.approve(world, t["DEMO-1002"].id, ACTOR,
                     edited_text="Hi Priya! Your saved items are still here. Shall I hold them?")
    approval.reject(world, t["DEMO-1006"].id, ACTOR, "no name on file")
    worker.execute_approved(world, run.id)

    m = outcomes.goal_metrics(world, RECOVER, run.id)
    assert m["funnel"]["sent"] == 2 and m["funnel"]["rejected"] == 1
    assert m["funnel"]["edited_before_approval"] == 1
    assert m["rates"]["approval_rate"] == round(2 / 3, 3)
    assert m["definition_of_done"]["done"] is False  # outcomes not measured yet
    assert m["definition_of_done"]["no_unauthorised_send"] is True

    simulate.purchase_cart(world, "DEMO-1001")
    later = datetime.now(timezone.utc) + timedelta(days=30)
    outcomes.attribute_outcomes(world, now=later)
    m = outcomes.goal_metrics(world, RECOVER, run.id)
    assert m["outcomes"]["converted"] == 1 and m["outcomes"]["no_conversion"] == 1
    assert m["rates"]["conversion_rate"] == 0.5
    assert m["definition_of_done"]["done"] is True
    assert m["simulated"] is True


# ------------------------------ LLM generators --------------------------------
class FakeChat:
    def __init__(self, content=None, exc=None, delay=0.0, usage=None):
        self.content, self.exc, self.delay, self.usage = content, exc, delay, usage
        self.seen = None

    def invoke(self, messages):
        self.seen = messages
        if self.delay:
            time.sleep(self.delay)
        if self.exc:
            raise self.exc
        return SimpleNamespace(content=self.content, usage_metadata=self.usage or {})


def _ctx(world, ref="DEMO-1001"):
    from app.models.growth import Customer
    from app.services.growth.context import build_context
    from app.services.growth.eligibility import latest_open_cart

    c = world.scalars(select(Customer).where(Customer.external_ref == ref)).one()
    return build_context(world, c, latest_open_cart(c))


def test_fact_sheet_never_contains_contact_details(world):
    facts = fact_sheet(RECOVER, _ctx(world))
    flat = str(facts)
    assert "+91" not in flat and "@" not in flat and "DEMO-1001" not in flat
    assert facts["first_name"] == "Rahul"
    assert "Sharma" not in flat


def test_parse_model_output_handles_fences_and_rejects_garbage():
    assert parse_model_output('```json\n{"text": "Hi!", "reason": "r"}\n```') == ("Hi!", "r")
    with pytest.raises(GenerationError):
        parse_model_output("Sure! Here is your message: Hi!")
    with pytest.raises(GenerationError):
        parse_model_output('{"text": ""}')


def test_llm_generator_returns_labelled_message_and_tokens(world):
    chat = FakeChat('{"text": "Hi Rahul! Your wedding picks are still in your cart. '
                    'Would you like to complete your order?", "reason": "cart items"}',
                    usage={"input_tokens": 300, "output_tokens": 40})
    msg = LLMGenerator("fake:model-a", chat_model=chat).generate(RECOVER, _ctx(world), {})
    assert msg.generated_by == "fake:model-a"
    assert msg.recommendation["tokens"] == {"input": 300, "output": 40}
    assert msg.recommendation["discount"] is None  # decided by code, not the model
    assert "+91" not in str(chat.seen)


def test_chain_falls_back_on_provider_error_then_guardrail_violation(world):
    down = LLMGenerator("fake:down", chat_model=FakeChat(exc=ConnectionError("503")))
    liar = LLMGenerator("fake:liar", chat_model=FakeChat(
        '{"text": "Hi Rahul! 20% off if you buy today. Hurry!", "reason": "x"}'))
    chain = FallbackChainGenerator([down, liar, TemplateGenerator()])
    msg = chain.generate(RECOVER, _ctx(world), {})
    assert msg.generated_by == FALLBACK_NAME
    trail = msg.recommendation["generation_trail"]
    assert [s["generator"] for s in trail] == ["fake:down", "fake:liar", FALLBACK_NAME]
    assert "PROVIDER_ERROR" in trail[0]["error"]
    assert "UNSUPPORTED_DISCOUNT_CLAIM" in trail[1]["error"]


def test_llm_timeout_moves_to_next_generator(world):
    slow = LLMGenerator("fake:slow", timeout_seconds=0.2, chat_model=FakeChat(
        '{"text": "Hi!", "reason": ""}', delay=1.0))
    chain = FallbackChainGenerator([slow, TemplateGenerator()])
    t0 = time.perf_counter()
    msg = chain.generate(RECOVER, _ctx(world), {})
    assert time.perf_counter() - t0 < 0.9
    assert msg.generated_by == FALLBACK_NAME
    assert "TIMEOUT" in msg.recommendation["generation_trail"][0]["error"]


def test_worker_with_unavailable_llm_still_drafts_every_task(world):
    down = LLMGenerator("fake:down", chat_model=FakeChat(exc=TimeoutError("no route")))
    worker = mk_worker(generator=FallbackChainGenerator([down, TemplateGenerator()]))
    run = worker.start_run(world, RECOVER)
    drafted = [t for t in tasks_by_ref(world, run).values()
               if t.status == TaskStatus.AWAITING_APPROVAL.value]
    assert len(drafted) == 3
    assert all(t.generated_by == FALLBACK_NAME for t in drafted)


def test_build_generator_modes(monkeypatch):
    get_settings.cache_clear()
    monkeypatch.delenv("GROWTH_LLM_PRIMARY", raising=False)
    monkeypatch.delenv("GROWTH_LLM_SECONDARY", raising=False)
    try:
        assert build_generator("template").name == FALLBACK_NAME
        assert build_generator("chain").name == FALLBACK_NAME  # nothing configured
        with pytest.raises(ValueError):
            build_generator("primary")
        monkeypatch.setenv("GROWTH_LLM_PRIMARY", "fake:a")
        monkeypatch.setenv("GROWTH_LLM_SECONDARY", "fake:b")
        get_settings.cache_clear()
        assert build_generator("chain").name == f"fake:a > fake:b > {FALLBACK_NAME}"
        assert build_generator("secondary").name == f"fake:b > {FALLBACK_NAME}"
    finally:
        get_settings.cache_clear()


# ------------------------------ HTTP API --------------------------------------
@pytest.fixture()
def api(client, world, monkeypatch):
    monkeypatch.setattr(runtime, "tool", SimulatedMessagingTool(failure_rate=0))
    return client


def test_api_requires_merchant_key_when_configured(api, monkeypatch):
    get_settings.cache_clear()
    monkeypatch.setenv("GROWTH_API_KEY", "k3y")
    try:
        assert api.get("/api/v1/growth/runs").status_code == 401
        assert api.post("/api/v1/growth/execute").status_code == 401
        ok = api.get("/api/v1/growth/runs", headers={"X-Merchant-Key": "k3y"})
        assert ok.status_code == 200
    finally:
        get_settings.cache_clear()


def test_api_full_flow_draft_approve_send_measure(api, world):
    r = api.post("/api/v1/growth/runs", json={"goal": RECOVER, "generator": "template"})
    assert r.status_code == 201
    run = r.json()
    assert run["status"] == "AWAITING_APPROVAL"

    detail = api.get(f"/api/v1/growth/runs/{run['id']}").json()
    by_ref = {t["customer_ref"]: t for t in detail["tasks"]}
    assert by_ref["DEMO-1005"]["status"] == "SKIPPED"  # opted out
    rahul = by_ref["DEMO-1001"]
    assert rahul["status"] == "AWAITING_APPROVAL"

    # Nothing is sent before approval.
    assert api.post("/api/v1/growth/execute").json() == {}
    assert world.scalar(select(func.count()).select_from(OutboundMessage)) == 0

    assert api.post(f"/api/v1/growth/tasks/{rahul['id']}/approve").status_code == 200
    assert api.post("/api/v1/growth/execute").json() == {"sent": 1}
    assert api.post("/api/v1/growth/execute").json() == {}  # no double send

    assert api.post("/api/v1/growth/dev/purchase-cart",
                    json={"customer_ref": "DEMO-1001"}).status_code == 200
    assert api.post("/api/v1/growth/outcomes/attribute").json() == {"converted": 1}

    task = api.get(f"/api/v1/growth/tasks/{rahul['id']}").json()
    assert task["outcome"] == "CONVERTED"
    assert len(task["outbound_messages"]) == 1
    assert {"TASK_APPROVED", "SEND_SUCCEEDED", "OUTCOME_MEASURED"} <= {
        e["event_type"] for e in task["events"]
    }
    m = api.get("/api/v1/growth/metrics", params={"run_id": run["id"]}).json()
    assert m["outcomes"]["converted"] == 1


def test_api_guardrail_rejects_invented_discount_edit(api):
    run = api.post("/api/v1/growth/runs", json={"goal": RECOVER}).json()
    tid = next(t["id"] for t in api.get(f"/api/v1/growth/runs/{run['id']}").json()["tasks"]
               if t["customer_ref"] == "DEMO-1001")
    r = api.post(f"/api/v1/growth/tasks/{tid}/approve",
                 json={"edited_text": "Hi Rahul! Flat 30% discount today only!"})
    assert r.status_code == 422
    assert "UNSUPPORTED_DISCOUNT_CLAIM" in r.json()["detail"]["violations"]
    assert api.get(f"/api/v1/growth/tasks/{tid}").json()["status"] == "AWAITING_APPROVAL"


def test_api_price_change_after_approval_blocks_send(api, world):
    run = api.post("/api/v1/growth/runs", json={"goal": RECOVER}).json()
    tid = next(t["id"] for t in api.get(f"/api/v1/growth/runs/{run['id']}").json()["tasks"]
               if t["customer_ref"] == "DEMO-1001")
    api.post(f"/api/v1/growth/tasks/{tid}/approve")
    task = api.get(f"/api/v1/growth/tasks/{tid}").json()
    sku = next(iter(task["price_snapshot"]))
    api.post("/api/v1/growth/dev/price",
             json={"sku": sku, "price_paise": task["price_snapshot"][sku] + 5000})
    assert api.post("/api/v1/growth/execute").json() == {"stale": 1}
    assert api.get(f"/api/v1/growth/tasks/{tid}").json()["status"] == "STALE"


def test_api_tool_outage_then_recovery_sends_exactly_once(api, world):
    run = api.post("/api/v1/growth/runs", json={"goal": RECOVER}).json()
    tid = next(t["id"] for t in api.get(f"/api/v1/growth/runs/{run['id']}").json()["tasks"]
               if t["customer_ref"] == "DEMO-1001")
    api.post(f"/api/v1/growth/tasks/{tid}/approve")
    api.post("/api/v1/growth/dev/tool-outage", json={"failure_rate": 1.0})
    runtime.tool._rng.seed(1)
    # retry_base_seconds defaults to 30s, so the retry is not due yet.
    assert api.post("/api/v1/growth/execute").json() == {"retrying": 1}
    api.post("/api/v1/growth/dev/tool-outage", json={"failure_rate": 0.0})
    t = world.get(WorkerTask, __import__("uuid").UUID(tid))
    t.next_retry_at = datetime.now(timezone.utc) - timedelta(seconds=1)  # time passes
    world.commit()
    assert api.post("/api/v1/growth/execute").json() == {"sent": 1}
    msgs = world.scalars(select(OutboundMessage)).all()
    assert len(msgs) == 1 and msgs[0].status == "SENT" and msgs[0].attempt == 2


def test_api_dev_routes_hidden_outside_development(api, monkeypatch):
    get_settings.cache_clear()
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("GROWTH_API_KEY", "k")
    try:
        r = api.post("/api/v1/growth/dev/tool-outage", json={"failure_rate": 1},
                     headers={"X-Merchant-Key": "k"})
        assert r.status_code == 404
    finally:
        get_settings.cache_clear()


def test_template_grammar_for_single_item_and_occasion(world):
    """Found while reading traces: one item was described as 'They are', and
    'for your festive' read badly."""
    msg = TemplateGenerator().generate(RECOVER, _ctx(world, "DEMO-1006"), {})
    assert "It is still available." in msg.text and "They are" not in msg.text
    msg = TemplateGenerator().generate(RECOVER, _ctx(world, "DEMO-1001"), {})
    assert "for your wedding plans:" in msg.text and "They are still available." in msg.text


def test_dev_reset_restores_simulated_price_and_stock(api, world):
    from app.models.product import Product

    p = world.scalars(select(Product).where(Product.stock_quantity > 0)).first()
    price, stock = p.price_paise, p.stock_quantity
    api.post("/api/v1/growth/dev/price", json={"sku": p.sku, "price_paise": price + 100})
    api.post("/api/v1/growth/dev/price", json={"sku": p.sku, "price_paise": price + 200})
    api.post("/api/v1/growth/dev/stock", json={"sku": p.sku, "quantity": 0})
    r = api.post("/api/v1/growth/dev/seed", params={"reset": True})
    assert r.status_code == 200 and r.json()["products_restored"] == 2
    world.refresh(p)
    assert (p.price_paise, p.stock_quantity) == (price, stock)


def test_llm_generator_loads_provider_keys_from_dotenv(monkeypatch, tmp_path):
    """Provider SDKs read keys from os.environ; .env must be loaded first."""
    import app.services.growth.llm_generator as mod

    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    (tmp_path / ".env").write_text("GROQ_API_KEY=from-dotenv\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    seen = {}

    def fake_init(model_id, **kw):
        import os
        seen["key"] = os.environ.get("GROQ_API_KEY")
        return FakeChat('{"text": "Hi!", "reason": ""}')

    monkeypatch.setattr("langchain.chat_models.init_chat_model", fake_init)
    LLMGenerator("groq:any")._model()
    assert seen["key"] == "from-dotenv"
    monkeypatch.delenv("GROQ_API_KEY", raising=False)