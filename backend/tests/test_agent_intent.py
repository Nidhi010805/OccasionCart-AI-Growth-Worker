"""Tests for AI shopping intent parsing."""

from fastapi.testclient import TestClient

from app.ai.schemas import ShoppingIntent


def test_parse_intent_endpoint(
    client: TestClient,
    monkeypatch,
) -> None:
    fake_intent = ShoppingIntent(
        occasion="wedding",
        event_time="night",
        budget_paise=1000000,
        style_preferences=[
            "royal",
            "elegant",
        ],
        priority_categories=[
            "JEWELLERY",
        ],
        low_priority_categories=[
            "FOOTWEAR",
        ],
        existing_outfit_type="lehenga",
        existing_outfit_color="lavender",
        requested_categories=[
            "JEWELLERY",
            "FOOTWEAR",
        ],
        user_constraints=[],
        needs_clarification=False,
        clarification_question=None,
    )

    monkeypatch.setattr(
        "app.api.agent.run_intent_graph",
        lambda raw_prompt: {
            "raw_prompt": raw_prompt,
            "intent": fake_intent,
            "error": None,
        },
    )

    response = client.post(
        "/api/v1/agent/parse-intent",
        json={
            "prompt": (
                "Bhai ki shaadi hai, night wedding hai, "
                "lavender lehenga already hai, budget 10k, "
                "jewellery premium and footwear cheap."
            )
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["intent"]["occasion"] == "wedding"

    assert (
        body["intent"]["budget_paise"]
        == 1000000
    )

    assert (
        "JEWELLERY"
        in body["intent"]["priority_categories"]
    )

    assert (
        "FOOTWEAR"
        in body["intent"]["low_priority_categories"]
    )

    assert (
        body["intent"]["existing_outfit_color"]
        == "lavender"
    )


def test_prompt_too_short_is_rejected(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/agent/parse-intent",
        json={
            "prompt": "hi",
        },
    )

    assert response.status_code == 422


def test_hinglish_intent_schema_supports_expected_values() -> None:
    intent = ShoppingIntent(
        occasion="wedding",
        budget_paise=800000,
        priority_categories=[
            "JEWELLERY",
        ],
        low_priority_categories=[
            "FOOTWEAR",
        ],
    )

    assert intent.budget_paise == 800000

    assert intent.priority_categories == [
        "JEWELLERY"
    ]


def test_intent_does_not_require_budget() -> None:
    intent = ShoppingIntent(
        occasion="party",
        style_preferences=[
            "minimal",
        ],
    )

    assert intent.budget_paise is None
    assert intent.needs_clarification is False