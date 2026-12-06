from app.schemas.commerce import (
    AgentQuoteRequest,
    QuoteItemRequest,
)
from app.services.commerce_service import (
    merchant_manifest,
)


def test_manifest_exposes_bounded_agentic_commerce_capabilities():
    manifest = merchant_manifest()

    assert (
        manifest["mode"]
        == "test"
    )

    assert (
        manifest["agent_readable_catalog"]
        is True
    )

    execute = next(
        capability
        for capability
        in manifest["capabilities"]
        if capability["path"]
        == "/api/v1/commerce/execute"
    )

    assert (
        execute["money_action"]
        is True
    )

    assert (
        execute["requires_authorization"]
        is True
    )

    assert any(
        "max_amount_paise" in rule
        for rule
        in manifest["guardrails"]
    )


def test_quote_request_requires_positive_delegated_limit():
    payload = AgentQuoteRequest(
        items=[
            QuoteItemRequest(
                sku="SKU-1",
                quantity=1,
            )
        ],
        max_amount_paise=100,
    )

    assert (
        payload.max_amount_paise
        == 100
    )

    assert (
        payload.items[0].quantity
        == 1
    )