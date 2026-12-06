"""Deterministic message guardrails.

The system has NO discount, coupon, or scarcity data, so any message claiming
one is unsupported and rejected. Any rupee amount must match a real amount from
the customer's context. This applies to generated AND merchant-edited messages.
"""

from __future__ import annotations

import re
from decimal import Decimal

MAX_MESSAGE_LENGTH = 600

_DISCOUNT = re.compile(
    r"(%|\bdiscounts?\b|\bcoupons?\b|\bcashback\b|\bpromo\b|\bfree (?:delivery|shipping|gift)\b"
    r"|\bflash sale\b|\bsale\b)",
    re.IGNORECASE,
)
_SCARCITY = re.compile(
    r"(\bonly \d+ (?:left|remaining)\b|\blast chance\b|\bhurry\b|\bselling fast\b"
    r"|\blimited stock\b|\bgoing fast\b)",
    re.IGNORECASE,
)
_AMOUNT = re.compile(r"(?:₹|Rs\.?\s?|INR\s?)\s?([\d,]+(?:\.\d{1,2})?)")


def rupees(paise: int) -> str:
    r, p = divmod(paise, 100)
    return f"₹{r:,}" if p == 0 else f"₹{r:,}.{p:02d}"


def _known_amounts(context: dict) -> set[int]:
    known: set[int] = set()
    cart = context.get("abandoned_cart")
    if cart:
        known.add(cart["total_paise"])
        for it in cart["items"]:
            known.add(it["live_price_paise"])
            known.add(it["snapshot_price_paise"])
            known.add(it["live_price_paise"] * it["quantity"])
    return known


def validate_message(text: str | None, context: dict) -> list[str]:
    """Return a list of violation codes (empty list = message is acceptable)."""
    violations: list[str] = []
    body = (text or "").strip()
    if not body:
        return ["EMPTY_MESSAGE"]
    if len(body) > MAX_MESSAGE_LENGTH:
        violations.append("TOO_LONG")
    if _DISCOUNT.search(body):
        violations.append("UNSUPPORTED_DISCOUNT_CLAIM")
    if _SCARCITY.search(body):
        violations.append("UNSUPPORTED_SCARCITY_CLAIM")

    known = _known_amounts(context)
    for raw in _AMOUNT.findall(body):
        paise = int((Decimal(raw.replace(",", "")) * 100).to_integral_value())
        if paise not in known:
            violations.append("UNKNOWN_PRICE_AMOUNT")
            break
    return violations