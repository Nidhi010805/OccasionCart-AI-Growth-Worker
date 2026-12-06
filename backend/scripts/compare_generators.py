"""Compare message generators on the SAME synthetic customer contexts.

Usage (from backend/, DATABASE_URL set, demo data seeded):

    python -m scripts.compare_generators                     # template only
    python -m scripts.compare_generators \
        --models google_genai:<gemini-model> groq:<open-weight-model> \
        --repeats 3 \
        --price google_genai:<gemini-model>=<in>,<out> \
        --price groq:<open-weight-model>=<in>,<out>

--price is USD per 1M input,output tokens. Prices change, so pass the
current ones from the provider's pricing page; without --price, cost is
reported as n/a rather than guessed.

Read-only: builds contexts with the same code the worker uses but creates no
tasks and sends nothing. Writes docs/eval/model_comparison.{md,json}.

Checks per message (all deterministic):
  ok            generator returned text without error
  guardrails    no discount/scarcity claim, no unknown rupee amount, length
  grounded      RECOVER: names at least one real cart item; REPEAT: n/a
  name_safe     greets only with the customer's real first name (or none)
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
from datetime import datetime, timezone
from pathlib import Path

from app.core.database import SessionLocal
from app.models.growth import GrowthGoal
from app.services.growth import eligibility
from app.services.growth.context import build_context
from app.services.growth.generator import TemplateGenerator
from app.services.growth.guardrails import validate_message
from app.services.growth.llm_generator import LLMGenerator

OUT = Path(__file__).resolve().parents[2] / "docs" / "eval"
_GREETING = re.compile(r"^\s*(?:hi|hello|hey|namaste)\s+([A-Z][a-z]+)", re.I)

PRIVACY = {
    "FALLBACK_TEMPLATE": "Local code. No data leaves the server.",
    "ollama": "Local open-weight model. Fact sheet stays on the machine.",
}
DEFAULT_PRIVACY = "Third-party API. Receives the minimised fact sheet only (no phone/email/ids)."


def contexts(db) -> list[tuple[str, str, dict]]:
    out = []
    for goal in (GrowthGoal.RECOVER_ABANDONED_CARTS.value,
                 GrowthGoal.INCREASE_REPEAT_PURCHASES.value):
        for customer, cart in eligibility.find_candidates(db, goal):
            res = eligibility.evaluate(db, customer, cart, goal)
            if not res.eligible:
                continue
            ctx = build_context(db, customer, cart)
            if ctx["contradictions"]:
                continue
            out.append((goal, customer.external_ref, ctx))
    return out


def check(goal: str, ctx: dict, text: str) -> dict:
    violations = validate_message(text, ctx)
    first = (ctx["profile"].get("name") or "").split(" ")[0] or None
    m = _GREETING.match(text)
    name_safe = (m is None) or (first is not None and m.group(1).lower() == first.lower())
    grounded = None
    if goal == GrowthGoal.RECOVER_ABANDONED_CARTS.value and ctx.get("abandoned_cart"):
        grounded = any(i["name"].lower() in text.lower() for i in ctx["abandoned_cart"]["items"])
    return {"guardrails_ok": not violations, "violations": violations,
            "name_safe": name_safe, "grounded": grounded}


def pct(values) -> str:
    vals = [v for v in values if v is not None]
    return f"{100 * sum(vals) / len(vals):.0f}%" if vals else "n/a"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", default=[])
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--price", action="append", default=[])
    ap.add_argument("--timeout", type=float, default=20.0)
    args = ap.parse_args()

    bad = [m for m in args.models if "<" in m or ">" in m or ":" not in m]
    if bad:
        raise SystemExit(
            f"Replace the placeholder(s) {bad} with real model ids in the form "
            "provider:model-id, e.g. groq:<id copied from console.groq.com/docs/models>."
        )

    prices = {}
    for p in args.price:
        model, _, nums = p.partition("=")
        i, o = (float(x) for x in nums.split(","))
        prices[model] = (i, o)

    if SessionLocal is None:
        raise SystemExit("DATABASE_URL is not configured.")
    db = SessionLocal()
    cases = contexts(db)
    if not cases:
        raise SystemExit("No eligible synthetic customers. Run: python -m scripts.seed_growth_demo")

    gens = [TemplateGenerator()] + [LLMGenerator(m, timeout_seconds=args.timeout)
                                    for m in args.models]
    rows, samples = [], []
    for gen in gens:
        results = []
        for goal, ref, ctx in cases:
            for _ in range(args.repeats if gen.name != "FALLBACK_TEMPLATE" else 1):
                rec = {"generator": gen.name, "goal": goal, "customer": ref}
                try:
                    msg = gen.generate(goal, ctx, {})
                    rec.update(ok=True, text=msg.text, latency_ms=msg.latency_ms,
                               tokens=msg.recommendation.get("tokens"),
                               **check(goal, ctx, msg.text))
                except Exception as exc:
                    rec.update(ok=False, error=str(exc)[:200])
                results.append(rec)
        samples.extend(results)
        good = [r for r in results if r["ok"]]
        lat = [r["latency_ms"] for r in good]
        tin = [(r.get("tokens") or {}).get("input") or 0 for r in good]
        tout = [(r.get("tokens") or {}).get("output") or 0 for r in good]
        cost = "n/a"
        if gen.name in prices and good:
            pi, po = prices[gen.name]
            per_msg = (statistics.mean(tin) * pi + statistics.mean(tout) * po) / 1e6
            cost = f"${per_msg * 1000:.4f} / 1k msgs"
        elif gen.name == "FALLBACK_TEMPLATE":
            cost = "$0"
        privacy = PRIVACY.get(gen.name) or PRIVACY.get(gen.name.split(":")[0], DEFAULT_PRIVACY)
        rows.append({
            "generator": gen.name, "calls": len(results),
            "success": pct([r["ok"] for r in results]),
            "guardrails_pass": pct([r.get("guardrails_ok") for r in good]),
            "grounded": pct([r.get("grounded") for r in good]),
            "name_safe": pct([r.get("name_safe") for r in good]),
            "p50_ms": int(statistics.median(lat)) if lat else None,
            "max_ms": max(lat) if lat else None,
            "cost": cost, "privacy": privacy,
            "errors": sorted({r["error"][:80] for r in results if not r["ok"]}),
        })
    db.close()

    OUT.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    (OUT / "model_comparison.json").write_text(
        json.dumps({"generated_at": stamp, "summary": rows, "samples": samples},
                   indent=2, ensure_ascii=False), encoding="utf-8")
    lines = [
        "# Message generator comparison", "",
        f"Generated {stamp} by `python -m scripts.compare_generators` on "
        f"{len(cases)} SYNTHETIC customer contexts. Re-run to refresh.", "",
        "| Generator | Calls | Success | Guardrails pass | Grounded in cart | Name safe "
        "| p50 latency | Max latency | Cost | Privacy |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| `{r['generator']}` | {r['calls']} | {r['success']} | {r['guardrails_pass']} "
            f"| {r['grounded']} | {r['name_safe']} | {r['p50_ms']} ms | {r['max_ms']} ms "
            f"| {r['cost']} | {r['privacy']} |")
    for r in rows:
        if r["errors"]:
            lines += ["", f"**Errors from `{r['generator']}`:** " + "; ".join(r["errors"])]
    lines += ["", "## Sample messages", ""]
    seen = set()
    for s in samples:
        key = (s["generator"], s["customer"])
        if s.get("ok") and key not in seen:
            seen.add(key)
            flag = "" if s["guardrails_ok"] else f" ⚠ {', '.join(s['violations'])}"
            lines.append(f"- `{s['generator']}` → {s['customer']}: \"{s['text']}\"{flag}")
    (OUT / "model_comparison.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:6 + len(rows)]))
    print(f"\nWrote {OUT / 'model_comparison.md'}")


if __name__ == "__main__":
    main()