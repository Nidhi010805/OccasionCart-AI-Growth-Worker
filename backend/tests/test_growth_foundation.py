"""Part 1 tests: growth schema, synthetic seed data, merchant auth dependency.

These run against the real Postgres test database (see conftest) - nothing is mocked.
"""

import pytest
from fastapi import APIRouter, Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings
from app.core.security import require_merchant
from app.models.growth import (
    AbandonedCart,
    Customer,
    OutboundMessage,
    TaskStatus,
    WorkerRun,
    WorkerTask,
)
from scripts.seed_growth_demo import seed
from tests.growth_helpers import make_catalog


def test_seed_creates_labelled_synthetic_customers(db_session):
    make_catalog(db_session)
    created = seed(db_session)
    assert created == 11

    customers = db_session.scalars(select(Customer)).all()
    assert len(customers) == 11
    assert all(c.is_synthetic for c in customers)
    assert all(c.external_ref.startswith("DEMO-") for c in customers)


def test_seed_is_idempotent(db_session):
    make_catalog(db_session)
    seed(db_session)
    assert seed(db_session) == 0
    assert db_session.scalar(select(func.count()).select_from(Customer)) == 11


def test_seed_covers_edge_cases(db_session):
    make_catalog(db_session)
    seed(db_session)
    by_ref = {c.external_ref: c for c in db_session.scalars(select(Customer)).all()}

    assert by_ref["DEMO-1005"].messaging_consent is False  # opted out
    assert by_ref["DEMO-1006"].name is None  # missing name
    assert by_ref["DEMO-1010"].phone is None  # no contact method
    assert by_ref["DEMO-1007"].abandoned_carts == []  # inactive, no cart

    # Stale-price scenario: snapshot is lower than the live product price.
    cart = by_ref["DEMO-1003"].abandoned_carts[0]
    assert any(i.unit_price_paise < i.product.price_paise for i in cart.items)

    # Out-of-stock scenario uses a real out-of-stock product.
    neha_cart = by_ref["DEMO-1004"].abandoned_carts[0]
    assert any(i.product.stock_quantity == 0 for i in neha_cart.items)

    # Cart total equals the sum of its item snapshots (no invented numbers).
    for c in db_session.scalars(select(AbandonedCart)).all():
        assert c.total_paise == sum(i.unit_price_paise * i.quantity for i in c.items)


def test_outbound_idempotency_key_is_unique_in_database(db_session):
    make_catalog(db_session)
    seed(db_session)
    cust = db_session.scalars(select(Customer)).first()
    run = WorkerRun(goal="RECOVER_ABANDONED_CARTS", llm_mode="FALLBACK_TEMPLATE")
    db_session.add(run)
    db_session.flush()
    task = WorkerTask(
        run_id=run.id,
        customer_id=cust.id,
        task_key=f"{cust.id}:x",
        status=TaskStatus.APPROVED.value,
    )
    db_session.add(task)
    db_session.flush()

    def msg():
        return OutboundMessage(
            task_id=task.id,
            customer_id=cust.id,
            recipient_id=cust.external_ref,
            body="hi",
            idempotency_key="same-key",
            status="SENT",
        )

    db_session.add(msg())
    db_session.flush()
    db_session.add(msg())
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_one_task_per_customer_cart_per_run(db_session):
    make_catalog(db_session)
    seed(db_session)
    cust = db_session.scalars(select(Customer)).first()
    run = WorkerRun(goal="RECOVER_ABANDONED_CARTS", llm_mode="FALLBACK_TEMPLATE")
    db_session.add(run)
    db_session.flush()
    for _ in range(2):
        db_session.add(WorkerTask(run_id=run.id, customer_id=cust.id, task_key="dup"))
    with pytest.raises(IntegrityError):
        db_session.flush()


# --- merchant auth dependency ------------------------------------------------
def _app_with_guard() -> TestClient:
    app = FastAPI()
    r = APIRouter()

    @r.get("/guarded")
    def guarded(actor: str = Depends(require_merchant)):
        return {"actor": actor}

    app.include_router(r)
    return TestClient(app)


@pytest.fixture()
def settings_env(monkeypatch):
    get_settings.cache_clear()
    yield monkeypatch
    get_settings.cache_clear()


def test_auth_key_required_when_configured(settings_env):
    settings_env.setenv("GROWTH_API_KEY", "s3cret")
    c = _app_with_guard()
    assert c.get("/guarded").status_code == 401
    assert c.get("/guarded", headers={"X-Merchant-Key": "wrong"}).status_code == 401
    ok = c.get("/guarded", headers={"X-Merchant-Key": "s3cret"})
    assert ok.status_code == 200 and ok.json()["actor"] == "merchant"


def test_auth_open_in_development_when_unset(settings_env):
    settings_env.delenv("GROWTH_API_KEY", raising=False)
    settings_env.setenv("APP_ENV", "development")
    assert _app_with_guard().get("/guarded").status_code == 200


def test_auth_fails_closed_outside_development(settings_env):
    settings_env.delenv("GROWTH_API_KEY", raising=False)
    settings_env.setenv("APP_ENV", "production")
    assert _app_with_guard().get("/guarded").status_code == 503