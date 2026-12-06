"""Message generation interface + the labelled FALLBACK_TEMPLATE generator.

The worker depends only on the `MessageGenerator` protocol. LLM-backed
generators (Part 4) implement the same interface. This template generator is
NOT an LLM: it is always labelled `FALLBACK_TEMPLATE` so a template message is
never presented as an AI-written one.

It only uses facts present in the context: customer name (if any), real cart
product names, real totals, real purchase history. No discounts, no invented
preferences.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Protocol

from app.models.growth import GrowthGoal
from app.services.growth.guardrails import rupees

FALLBACK_NAME = "FALLBACK_TEMPLATE"


@dataclass
class GeneratedMessage:
    text: str
    generated_by: str
    latency_ms: int
    reason: str
    recommendation: dict = field(default_factory=dict)


class MessageGenerator(Protocol):
    name: str

    def generate(self, goal: str, context: dict, eligibility: dict) -> GeneratedMessage: ...


def _first_name(context: dict) -> str | None:
    name = context["profile"].get("name")
    return name.split()[0] if name else None


def _names(items: list[dict]) -> str:
    names = [i["name"] for i in items]
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return f"{names[0]}, {names[1]} and {len(names) - 2} more"


class TemplateGenerator:
    name = FALLBACK_NAME

    def generate(self, goal: str, context: dict, eligibility: dict) -> GeneratedMessage:
        t0 = time.perf_counter()
        first = _first_name(context)
        greeting = f"Hi {first}!" if first else "Hi!"

        if goal == GrowthGoal.RECOVER_ABANDONED_CARTS.value:
            cart = context["abandoned_cart"]
            items = cart["items"]
            n = len(items)
            count = f"{n} item" if n == 1 else f"{n} items"
            if cart.get("occasion"):
                # "for your festive plans" reads naturally for every occasion
                # tag in the catalog (wedding, party, festive, reception...).
                lead = (
                    f"You recently picked {count} for your {cart['occasion']} plans: "
                    f"{_names(items)}."
                )
            else:
                lead = f"You left {count} in your cart: {_names(items)}."
            still = "It is still available." if n == 1 else "They are still available."
            text = (
                f"{greeting} {lead} Cart total: {rupees(cart['total_paise'])}. "
                f"{still} Would you like to complete your order?"
            )
            orders = context["purchases"]["order_count"]
            reason = (
                f"Cart of {n} item(s) worth {rupees(cart['total_paise'])} was abandoned "
                f"{cart['hours_since_abandoned']}h ago; customer has opted in; no follow-up "
                f"inside the cooldown window; all items in stock at the saved prices."
                + (f" Customer has {orders} past order(s)." if orders else " No past orders on record.")
            )
            rec = {
                "action": "SEND_CART_REMINDER",
                "product_skus": [i["sku"] for i in items],
                "discount": None,
                "note": "No discount suggested: the system holds no discount data.",
            }
        else:
            p = context["purchases"]
            days = p["days_since_last_purchase"]
            cats = list(p["preferred_categories"].keys())
            parts = [f"{greeting} It has been a while since your last order ({days} days ago)."]
            if cats:
                parts.append(f"You previously shopped our {cats[0].lower()} range.")
            parts.append("Would you like to take another look?")
            text = " ".join(parts)
            reason = (
                f"Last purchase was {days} days ago (inactive threshold met); customer has "
                f"opted in; {p['order_count']} past order(s) on record."
            )
            rec = {
                "action": "SEND_REPEAT_PURCHASE_NUDGE",
                "categories_from_history": cats[:2],
                "discount": None,
                "note": "No discount suggested: the system holds no discount data.",
            }

        return GeneratedMessage(
            text=text,
            generated_by=self.name,
            latency_ms=int((time.perf_counter() - t0) * 1000),
            reason=reason,
            recommendation=rec,
        )