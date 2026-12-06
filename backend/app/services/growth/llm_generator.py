"""LLM-backed message generators + a fallback chain.

Division of labour (see docs/ARCHITECTURE.md, "Inference engineering"):

* Deterministic code decides WHO is contacted, WHEN, and whether a send is
  still valid (eligibility, freshness, consent, approval, idempotency).
* An LLM only writes the WORDING of one short message from a minimised fact
  sheet. Its output is untrusted: the same guardrails that check merchant
  edits check it (no discounts, no scarcity, no unknown rupee amounts).

Privacy: the model never sees phone numbers, emails, customer ids or full
names. Only first name (if known), product names, real rupee totals, the
occasion and past categories are sent (`fact_sheet`).

`FallbackChainGenerator` tries generators in order (e.g. primary LLM ->
secondary LLM -> FALLBACK_TEMPLATE). A timeout, provider error, malformed
output or guardrail violation moves to the next one, and every hop is
recorded so the merchant can see which model actually wrote a message.
"""

from __future__ import annotations

import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import dataclass

from app.core.config import get_settings
from app.models.growth import GrowthGoal
from app.services.growth.generator import (
    GeneratedMessage,
    MessageGenerator,
    TemplateGenerator,
)
from app.services.growth.guardrails import MAX_MESSAGE_LENGTH, rupees, validate_message

SYSTEM_PROMPT = """You write ONE short WhatsApp follow-up for a small Indian \
fashion-accessories shop. Rules:
- Use ONLY the facts in the fact sheet. Never invent names, products, \
prices, discounts, coupons, free delivery, sales, stock levels or deadlines.
- If first_name is null, greet with just "Hi!".
- Mention rupee amounts only if they appear in the fact sheet, written exactly.
- No pressure or urgency words (hurry, last chance, only N left, selling fast).
- Friendly, simple English a busy shopper understands. Max 3 sentences, \
under 350 characters.
- End with a soft question, e.g. "Would you like to complete your order?"
Return ONLY JSON: {"text": "<message>", "reason": "<one line: which facts you used>"}"""


def fact_sheet(goal: str, context: dict) -> dict:
    """The ONLY customer data an LLM sees (data minimisation)."""
    name = context["profile"].get("name")
    facts: dict = {
        "goal": goal,
        "first_name": name.split()[0] if name else None,
        "past_order_count": context["purchases"]["order_count"],
        "past_categories": list(context["purchases"]["preferred_categories"].keys())[:3],
    }
    if goal == GrowthGoal.RECOVER_ABANDONED_CARTS.value and context.get("abandoned_cart"):
        cart = context["abandoned_cart"]
        facts["cart"] = {
            "occasion": cart.get("occasion"),
            "items": [i["name"] for i in cart["items"]],
            "cart_total": rupees(cart["total_paise"]),
            "all_items_in_stock_at_saved_price": cart["freshness"]["fresh"],
        }
    else:
        facts["days_since_last_purchase"] = context["purchases"]["days_since_last_purchase"]
    return facts


class GenerationError(Exception):
    pass


_JSON = re.compile(r"\{.*\}", re.S)


def parse_model_output(raw: str) -> tuple[str, str]:
    """Extract {"text","reason"} from a model reply (tolerates ```json fences)."""
    m = _JSON.search(raw or "")
    if not m:
        raise GenerationError("MALFORMED_OUTPUT: no JSON object in reply")
    try:
        data = json.loads(m.group(0))
    except json.JSONDecodeError as exc:
        raise GenerationError(f"MALFORMED_OUTPUT: {exc}") from exc
    text = str(data.get("text") or "").strip()
    if not text:
        raise GenerationError("MALFORMED_OUTPUT: empty text")
    return text, str(data.get("reason") or "").strip()


def _content_text(content) -> str:
    """LangChain content may be a str or a list of content blocks."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            b.get("text", "") if isinstance(b, dict) else str(b) for b in content
        )
    return str(content)


@dataclass
class LLMGenerator:
    """Wraps any LangChain chat model id ("provider:model"), e.g. a hosted
    Gemini model via "google_genai:...", a hosted open-weight model via
    "groq:..." or a local open-weight model via "ollama:..."."""

    model_id: str
    timeout_seconds: float | None = None
    chat_model: object | None = None  # injectable for tests

    @property
    def name(self) -> str:
        return self.model_id

    def _model(self):
        if self.chat_model is None:
            from dotenv import find_dotenv, load_dotenv
            from langchain.chat_models import init_chat_model

            # Provider SDKs read GOOGLE_API_KEY / GROQ_API_KEY from the process
            # environment, but pydantic Settings only loads its own fields from
            # .env. Load .env into os.environ (never overrides real env vars).
            load_dotenv(find_dotenv(usecwd=True))

            self.chat_model = init_chat_model(self.model_id, temperature=0.3)
        return self.chat_model

    def generate(self, goal: str, context: dict, eligibility: dict) -> GeneratedMessage:
        timeout = self.timeout_seconds or get_settings().growth_llm_timeout_seconds
        facts = fact_sheet(goal, context)
        messages = [
            ("system", SYSTEM_PROMPT),
            ("human", "Fact sheet:\n" + json.dumps(facts, ensure_ascii=False)),
        ]
        t0 = time.perf_counter()
        pool = ThreadPoolExecutor(max_workers=1)
        try:
            reply = pool.submit(self._model().invoke, messages).result(timeout=timeout)
        except FutureTimeout as exc:
            raise GenerationError(f"TIMEOUT after {timeout}s") from exc
        except GenerationError:
            raise
        except Exception as exc:  # provider down, auth error, quota...
            raise GenerationError(f"PROVIDER_ERROR: {type(exc).__name__}: {exc}") from exc
        finally:
            pool.shutdown(wait=False, cancel_futures=True)
        latency = int((time.perf_counter() - t0) * 1000)

        text, model_reason = parse_model_output(_content_text(getattr(reply, "content", reply)))
        usage = getattr(reply, "usage_metadata", None) or {}
        # Deterministic code, not the model, owns the recommendation itself.
        base = TemplateGenerator().generate(goal, context, eligibility)
        return GeneratedMessage(
            text=text[: MAX_MESSAGE_LENGTH + 1],
            generated_by=self.model_id,
            latency_ms=latency,
            reason=base.reason,
            recommendation={
                **base.recommendation,
                "model_reason": model_reason,
                "tokens": {
                    "input": usage.get("input_tokens"),
                    "output": usage.get("output_tokens"),
                },
            },
        )


class FallbackChainGenerator:
    """Try each generator in order; the first guardrail-clean message wins."""

    def __init__(self, generators: list[MessageGenerator]) -> None:
        if not generators:
            raise ValueError("At least one generator is required.")
        self.generators = generators
        self.name = " > ".join(g.name for g in generators)

    def generate(self, goal: str, context: dict, eligibility: dict) -> GeneratedMessage:
        trail: list[dict] = []
        t0 = time.perf_counter()
        for gen in self.generators:
            try:
                msg = gen.generate(goal, context, eligibility)
            except Exception as exc:
                trail.append({"generator": gen.name, "ok": False, "error": str(exc)[:200]})
                continue
            violations = validate_message(msg.text, context)
            if violations:
                trail.append({"generator": gen.name, "ok": False,
                              "error": "GUARDRAIL: " + ", ".join(violations),
                              "rejected_text": msg.text[:300]})
                continue
            trail.append({"generator": gen.name, "ok": True, "latency_ms": msg.latency_ms})
            msg.recommendation = {**msg.recommendation, "generation_trail": trail}
            msg.latency_ms = int((time.perf_counter() - t0) * 1000)
            return msg
        raise GenerationError("All generators failed: " + json.dumps(trail)[:400])


def build_generator(mode: str | None = None) -> MessageGenerator:
    """Pick the generator for a run.

    mode = "template"  -> FALLBACK_TEMPLATE only (no LLM, no network)
           "primary"   -> primary LLM, then template
           "secondary" -> secondary LLM, then template
           "chain"/None-> primary -> secondary -> template (configured ones only)
    """
    s = get_settings()
    template = TemplateGenerator()
    mode = (mode or "chain").lower()
    if mode == "template":
        return template
    chosen: list[MessageGenerator] = []
    if mode in ("primary", "chain") and s.growth_llm_primary:
        chosen.append(LLMGenerator(s.growth_llm_primary))
    if mode in ("secondary", "chain") and s.growth_llm_secondary:
        chosen.append(LLMGenerator(s.growth_llm_secondary))
    if mode in ("primary", "secondary") and not chosen:
        raise ValueError(f"GROWTH_LLM_{mode.upper()} is not configured.")
    if not chosen:
        return template
    return FallbackChainGenerator([*chosen, template])