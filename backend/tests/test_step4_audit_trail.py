"""Tests for Step 4 - Agent Commerce Audit Trail.

These complement tests/test_audit.py (session, cart, approval and
cross-sell events). The LLM intent parser is replaced with a fixed
ShoppingIntent so the tests are deterministic and need no API key.
"""

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.schemas import ShoppingIntent
from app.models.audit_event import AuditActorType, AuditEventType
from app.models.product import Product, ProductCategory
from app.models.shopping_session import SessionStatus, ShoppingSession
from app.services.audit_service import log_event


def _make_product(db: Session, *, price_paise: int = 100000) -> Product:
    product = Product(
        sku=f"TST-{uuid.uuid4().hex[:8].upper()}",
        name="Audit Trail Jewellery",
        category=ProductCategory.JEWELLERY,
        description="Test product.",
        price_paise=price_paise,
        currency="INR",
        primary_color="gold",
        secondary_colors=[],
        style_tags=["royal"],
        occasion_tags=["wedding"],
        material="test",
        stock_quantity=20,
        image_url=None,
        is_active=True,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@pytest.fixture
def fixed_intent(monkeypatch):
    intent = ShoppingIntent(
        occasion="wedding",
        budget_paise=1000000,
        style_preferences=["royal"],
        priority_categories=["JEWELLERY"],
        requested_categories=["JEWELLERY"],
    )
    monkeypatch.setattr("app.ai.graph.parse_shopping_intent", lambda prompt: intent)
    return intent


def _run_agent(client: TestClient) -> dict:
    response = client.post(
        "/api/v1/agent/run",
        json={"prompt": "Wedding look under 10k", "create_cart": True},
    )
    assert response.status_code == 200
    return response.json()


def _audit(client: TestClient, session_id: str) -> dict:
    response = client.get(f"/api/v1/merchant/sessions/{session_id}/audit")
    assert response.status_code == 200
    return response.json()


def test_agent_run_logs_intent_and_plan_events(
    client: TestClient, db_session: Session, fixed_intent
) -> None:
    _make_product(db_session)
    body = _run_agent(client)

    event_types = [e["event_type"] for e in _audit(client, body["cart"]["session_id"])["events"]]

    assert "INTENT_PARSED" in event_types
    assert "PLAN_CREATED" in event_types


def test_events_are_returned_in_chronological_order(
    client: TestClient, db_session: Session, fixed_intent
) -> None:
    _make_product(db_session)
    body = _run_agent(client)

    events = _audit(client, body["cart"]["session_id"])["events"]
    timestamps = [e["created_at"] for e in events]

    assert timestamps == sorted(timestamps)
    assert len(events) >= 2


def test_reading_audit_trail_creates_no_events(
    client: TestClient, db_session: Session, fixed_intent
) -> None:
    _make_product(db_session)
    session_id = _run_agent(client)["cart"]["session_id"]

    first = _audit(client, session_id)["total"]
    second = _audit(client, session_id)["total"]

    assert first == second


def test_cart_mutations_record_cart_version(
    client: TestClient, db_session: Session, fixed_intent
) -> None:
    product = _make_product(db_session)
    body = _run_agent(client)
    cart_id = body["cart"]["cart_id"]

    add = client.post(
        f"/api/v1/carts/{cart_id}/items",
        json={"product_id": str(product.id), "quantity": 1},
    )
    assert add.status_code == 200

    events = _audit(client, body["cart"]["session_id"])["events"]
    added = [e for e in events if e["event_type"] == "PRODUCT_ADDED"]

    assert added
    assert "cart_version" in added[-1]["metadata_json"]


def test_unserialisable_metadata_is_rejected_not_stored(db_session: Session) -> None:
    """Audit metadata must be JSON-safe. An unknown object fails loudly at
    write time instead of being silently stored or dropped."""
    session = ShoppingSession(
        raw_user_prompt="test",
        budget_paise=100000,
        occasion="test",
        status=SessionStatus.CREATED,
    )
    db_session.add(session)
    db_session.commit()

    with pytest.raises(TypeError):
        log_event(
            db_session,
            session_id=session.id,
            event_type=AuditEventType.SESSION_CREATED,
            actor_type=AuditActorType.USER,
            metadata={"unknown_nested_type": object()},
        )


def test_audit_trail_is_scoped_to_one_session(
    client: TestClient, db_session: Session, fixed_intent
) -> None:
    _make_product(db_session)
    first = _run_agent(client)["cart"]["session_id"]
    second = _run_agent(client)["cart"]["session_id"]

    assert first != second
    for event in _audit(client, first)["events"]:
        assert event["session_id"] == first
