from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.audit_event import AuditActorType, AuditEventType
from app.models.product import Product
from app.schemas.commerce import AgentQuoteRequest
from app.schemas.shopping_session import ShoppingSessionCreate
from app.services.approval_service import approve_cart
from app.services.audit_service import log_event
from app.services.cart_service import add_product, create_cart
from app.services.checkout_service import create_payment_order
from app.services.razorpay_service import get_public_key_id
from app.services.session_service import create_session


class AgentCommerceError(Exception):
    code = "AGENT_COMMERCE_ERROR"


class AgentAuthorizationRequiredError(AgentCommerceError):
    code = "BUYER_AUTHORIZATION_REQUIRED"


class AgentQuoteChangedError(AgentCommerceError):
    code = "QUOTE_CHANGED"


class AgentQuoteBlockedError(AgentCommerceError):
    code = "QUOTE_BLOCKED"


@dataclass
class QuoteResult:
    quote_id: str
    amount_paise: int
    max_amount_paise: int
    within_delegated_limit: bool
    executable: bool
    lines: list[dict]
    blocked_reasons: list[str]


def merchant_manifest() -> dict:
    return {
        "merchant": "OccasionCart AI",
        "protocol_version": "occasioncart-agent-commerce/1.0",
        "mode": "test",
        "currency": "INR",
        "settlement_provider": "Razorpay Test Mode",
        "agent_readable_catalog": True,
        "capabilities": [
            {
                "name": "Discover catalog",
                "method": "GET",
                "path": "/api/v1/commerce/catalog",
                "money_action": False,
                "requires_authorization": False,
            },
            {
                "name": "Create bounded quote",
                "method": "POST",
                "path": "/api/v1/commerce/quote",
                "money_action": False,
                "requires_authorization": False,
            },
            {
                "name": "Create Razorpay Test Mode order",
                "method": "POST",
                "path": "/api/v1/commerce/execute",
                "money_action": True,
                "requires_authorization": True,
            },
        ],
        "guardrails": [
            "Every SKU must exist in the merchant catalog and be active.",
            "Requested quantity must be in stock.",
            "The final amount cannot exceed the buyer-delegated max_amount_paise.",
            "Execution requires buyer_authorized=true.",
            "Execution re-computes the quote and rejects stale quote IDs.",
            "The exact cart snapshot is approved before a Razorpay order is created.",
        ],
        "auditability": [
            "Session, cart, approval, checkout and Razorpay-order events are recorded.",
            "Payment is only completed after server-side Razorpay signature verification.",
        ],
    }


def _quote_hash(lines: list[dict], max_amount_paise: int) -> str:
    canonical = {
        "currency": "INR",
        "max_amount_paise": max_amount_paise,
        "lines": [
            {
                "sku": line["sku"],
                "quantity": line["quantity"],
                "unit_price_paise": line["unit_price_paise"],
            }
            for line in lines
        ],
    }
    encoded = json.dumps(
        canonical,
        sort_keys=True,
        separators=(",", ":"),
    ).encode()

    return "q_" + hashlib.sha256(encoded).hexdigest()[:32]


def build_quote(
    db: Session,
    request: AgentQuoteRequest,
) -> QuoteResult:
    lines: list[dict] = []
    blocked: list[str] = []
    seen: set[str] = set()

    for requested in request.items:
        sku = requested.sku.strip()

        if sku in seen:
            blocked.append(
                f"Duplicate SKU in request: {sku}"
            )
            continue

        seen.add(sku)

        product = db.scalar(
            select(Product).where(
                Product.sku == sku
            )
        )

        if product is None:
            blocked.append(
                f"Unknown SKU: {sku}"
            )
            continue

        if not product.is_active:
            blocked.append(
                f"Inactive SKU: {sku}"
            )
            continue

        if product.stock_quantity < requested.quantity:
            blocked.append(
                f"Insufficient stock for {sku}: "
                f"requested {requested.quantity}, "
                f"available {product.stock_quantity}."
            )
            continue

        line_total = (
            product.price_paise
            * requested.quantity
        )

        lines.append(
            {
                "product_id": product.id,
                "sku": product.sku,
                "name": product.name,
                "quantity": requested.quantity,
                "unit_price_paise": product.price_paise,
                "line_total_paise": line_total,
            }
        )

    amount = sum(
        line["line_total_paise"]
        for line in lines
    )

    within_limit = (
        amount
        <= request.max_amount_paise
    )

    if not within_limit:
        blocked.append(
            f"Quote amount {amount} paise exceeds delegated limit "
            f"{request.max_amount_paise} paise."
        )

    executable = (
        not blocked
        and bool(lines)
    )

    return QuoteResult(
        quote_id=_quote_hash(
            lines,
            request.max_amount_paise,
        ),
        amount_paise=amount,
        max_amount_paise=request.max_amount_paise,
        within_delegated_limit=within_limit,
        executable=executable,
        lines=lines,
        blocked_reasons=blocked,
    )


def execute_authorized_quote(
    db: Session,
    *,
    request: AgentQuoteRequest,
    quote_id: str,
    buyer_authorized: bool,
    buyer_reference: str | None,
) -> dict:
    # Fail before creating any commerce records
    # if payment configuration is absent.
    get_public_key_id()

    quote = build_quote(
        db,
        request,
    )

    if not buyer_authorized:
        raise AgentAuthorizationRequiredError(
            "Execution is blocked until the AI buyer "
            "explicitly authorizes this quote."
        )

    if not quote.executable:
        raise AgentQuoteBlockedError(
            quote.blocked_reasons[0]
            if quote.blocked_reasons
            else "Quote is not executable."
        )

    if quote.quote_id != quote_id:
        raise AgentQuoteChangedError(
            "The catalog, price, quantity, or delegated limit "
            "changed. Request a fresh quote."
        )

    shopping_session = create_session(
        db,
        ShoppingSessionCreate(
            raw_user_prompt=(
                "AI buyer transaction"
                + (
                    f" · {buyer_reference}"
                    if buyer_reference
                    else ""
                )
            ),
            budget_paise=request.max_amount_paise,
            occasion="AI buyer checkout",
            style_preferences=[],
            priority_categories=[],
        ),
        actor_type=AuditActorType.AGENT,
    )

    log_event(
        db,
        session_id=shopping_session.id,
        event_type=AuditEventType.AGENT_QUOTE_AUTHORIZED,
        actor_type=AuditActorType.AGENT,
        message="AI buyer authorized an exact bounded quote.",
        metadata={
            "quote_id": quote.quote_id,
            "amount_paise": quote.amount_paise,
            "max_amount_paise": request.max_amount_paise,
            "buyer_reference": buyer_reference,
        },
        commit=True,
    )

    cart = create_cart(
        db,
        shopping_session.id,
    )

    for line in quote.lines:
        cart = add_product(
            db,
            cart_id=cart.id,
            product_id=line["product_id"],
            quantity=line["quantity"],
            actor_type=AuditActorType.AGENT,
        )

    approval = approve_cart(
        db,
        cart.id,
        actor_type=AuditActorType.AGENT,
    )

    payment_result = create_payment_order(
        db,
        cart.id,
    )

    if not payment_result["success"]:
        validation = payment_result["validation"]

        first = (
            validation.violations[0]
            if validation.violations
            else None
        )

        raise AgentQuoteBlockedError(
            first.message
            if first
            else "Checkout validation blocked the transaction."
        )

    order = payment_result["order"]

    return {
        "session": shopping_session,
        "cart": cart,
        "approval": approval,
        "order": order,
        "key_id": payment_result["key_id"],
        "quote": quote,
    }