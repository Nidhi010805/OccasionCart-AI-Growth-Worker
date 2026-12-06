# Evaluation report

**Scope.** Everything below was produced on synthetic data: 11 `DEMO-*`
customers, a synthetic 600-product catalogue, and a simulated messaging
provider. The numbers show **that the system behaves correctly**. They do
**not** show business impact. Real-world impact can only be measured with real
merchants (see [BUSINESS_GOAL.md](BUSINESS_GOAL.md#5-assumptions-that-need-validation)).

How to reproduce everything here:

```bash
cd backend
python -m pytest                       # 214 tests (needs TEST_DATABASE_URL)
python -m scripts.run_scenarios        # 9 scenarios -> docs/traces, docs/eval
python -m scripts.compare_generators   # -> docs/eval/model_comparison.md
```

## 1. Scenario results

Full table with links: [eval/scenario_results.md](eval/scenario_results.md).

| Scenario | Type | What happened | Result |
|---|---|---|---|
| [happy_path](traces/happy_path.md) | Success | 10 customers evaluated, 7 skipped with reasons, 3 drafted. Merchant approved 1, edited and approved 1, rejected 1. 2 sent, a second `execute` sent nothing. One synthetic customer bought, the other window closed with no purchase. Definition of Done met | 8/8 checks |
| [price_changed](traces/price_changed.md) | Adverse | Price raised 10% **after** approval → task `STALE`, nothing sent, exact change logged | 4/4 |
| [out_of_stock](traces/out_of_stock.md) | Adverse | Item sold out after approval → `STALE`, nothing sent | 3/3 |
| [tool_outage](traces/tool_outage.md) | Adverse | Provider fails once for one customer (sent on attempt 2), keeps failing for another (`FAILED` after the 3-attempt cap). Exactly one message delivered | 4/4 |
| [crash_and_restart](traces/crash_and_restart.md) | Adverse | Process "dies" after delivering one message but before recording it, and while sending another. Restart recovery: first is **deduplicated**, second sent once, unapproved task untouched, second recovery is a no-op | 6/6 |
| [pause_resume](traces/pause_resume.md) | Adverse | Paused run sends nothing even with an approved task; resume sends it once | 3/3 |
| [unauthorised_action](traces/unauthorised_action.md) | Adverse | Tool called directly on an unapproved task → refused. Status forced to `APPROVED` with no approver → `not_sendable`. Merchant edit "Extra 20% discount today only, hurry!" → rejected for `UNSUPPORTED_DISCOUNT_CLAIM` and `UNSUPPORTED_SCARCITY_CLAIM` | 4/4 |
| [missing_and_contradictory](traces/missing_and_contradictory.md) | Adverse | Each edge-case customer skipped for the right reason (stale price, out of stock, no consent, cooldown, already bought, no phone, cart too recent). Customer with no name gets "Hi!", not an invented name | 8/8 |
| [llm_unavailable](traces/llm_unavailable.md) | Adverse | LLM writer unavailable (in my run the Groq provider package was not yet installed, so every call failed with `PROVIDER_ERROR`) → each draft fell back to the labelled template, and the failure is recorded per task | 2/2 |

### Happy-path metrics (synthetic, n is tiny)

| Funnel | Value |
|---|---|
| Candidates evaluated / skipped / drafted | 10 / 7 / 3 |
| Approved / rejected / edited before approval | 2 / 1 / 1 |
| Approval rate / edit rate | 66.7% / 50% |
| Sent / converted / conversion rate | 2 / 1 / 50% |
| Recovered value | ₹8,690 |

These numbers come from a scripted scenario where **I decided** that one
synthetic customer buys. They test the attribution code. They say nothing
about whether reminders work.

## 2. Automated tests

`214 passed` against PostgreSQL. The growth worker alone has 112 tests across
`test_growth_foundation.py`, `test_growth_core.py`, `test_growth_worker.py`
and `test_growth_api_outcomes.py`. They cover rules, context, memory,
guardrails, approval, idempotent sending, retries, staleness, pause/resume,
crash recovery, outcome attribution, LLM fallback (provider error, timeout,
malformed JSON, guardrail violation), privacy of the LLM fact sheet, and
the HTTP API with and without the merchant key.

## 3. Inference comparison

Run on 2026-12-06 with `--repeats 3` on the 4 eligible synthetic customers
(3 cart recovery, 1 repeat purchase). Full output and every sample message:
[eval/model_comparison.md](eval/model_comparison.md).

| Writer | Type | Success | Guardrails / grounded / name-safe | p50 latency | Max latency | Data leaves server? |
|---|---|---|---|---|---|---|
| `FALLBACK_TEMPLATE` | Deterministic code | 4/4 (100%) | 100% / 100% / 100% | 0 ms | 0 ms | No |
| `google_genai:gemini-3.6-flash` | Hosted proprietary LLM | **9/12 (75%)**, 3 × `TIMEOUT after 20.0s` | 100% / 100% / 100% | 5.1 s | 10.1 s | Yes, minimised fact sheet only |
| `groq:openai/gpt-oss-20b` | Hosted **open-weight** LLM | 12/12 (100%) | 100% / 100% / 100% | 3.8 s | 8.4 s | Yes, minimised fact sheet only |

**What the numbers do and do not show**

* **Reliability.** Gemini timed out on 3 of 12 calls (the 20 s limit). In the
  worker, each of those drafts would have fallen back to the template, so no
  customer would have been skipped. Groq returned every call but hit its
  free-tier rate limit (`429 Too Many Requests`) several times. Its SDK retried
  automatically, which inflated some latencies, so max latency here is partly
  waiting, not model speed.
* **Safety on the checked rules.** Every reply that came back passed the
  guardrails, mentioned real cart items and used only the real first name.
* **A gap the guardrails do not catch.** For the repeat-purchase customer
  (DEMO-1007), Gemini wrote "explore our latest collection" and Groq wrote
  "see what's new". The store has no data about new arrivals, so this is a
  mild unsupported claim. The current guardrails only check discounts,
  urgency and rupee amounts, so it passed. See Limitations and Improvements.
* **Wording.** Both models wrote more natural sentences than the template
  ("We noticed you left…"). Groq repeated the fact "still in stock at the
  saved price", which is true and useful. Whether merchants actually prefer
  this wording can only be measured by their edit and approval rates.
* **Cost** was not computed (free tiers were used; prices were not passed
  with `--price`). Each message uses a fact sheet of a few hundred tokens.
* **Sample size** is tiny: 4 contexts, 12 calls per model.

**Conclusion**

For this prototype I would configure the open-weight GPT-OSS-20B on Groq as the
primary writer, Gemini as the secondary, and keep the template as the final
fallback. Groq answered all 12 calls and was faster at the median (3.8 s vs
5.1 s), while Gemini timed out on 3 of 12. Both models passed every guardrail
and stayed grounded in the real cart, and their wording was more natural than
the template's.

I would still not let an LLM run without the merchant's approval. Both models
added a small claim the store cannot back up ("our latest collection", "see
what's new"), which my guardrails did not catch. Since the template was 100%
reliable, instant, free and kept all data on the server, it remains the safe
default, and an LLM has to earn its place through lower merchant edit rates.

Next, I would add a guardrail for claims about new or latest stock, repeat the
comparison on more customer contexts, include real prices to compare cost, and
test a local open-weight model through Ollama so no customer data leaves the
machine.

**How to choose, given the measurements:**

* **Quality** = guardrail pass rate × grounded × name-safe, *plus* merchant
  edit rate in real use. A model that fails guardrails 10% of the time still
  works, because of the fallback, but wastes latency and money.
* **Cost**: messages are ~60 words from a ~300-token fact sheet. At this size
  any small model is cheap. Cost matters less than reliability.
* **Latency**: drafting is not real-time (the merchant reviews later), so
  even a few seconds is acceptable. The 20s timeout protects the run.
* **Privacy**: a local open-weight model keeps even the minimised fact sheet
  on the machine. That matters more once real customer names are involved.
* **When code is better**: for every decision, and for the message itself
  until a model shows clearly better merchant approval/edit rates.

## 4. Problems found and fixed while building

These came from running the system, not from planning:

1. **Generation failure failed the whole task.** Originally a crashing
   message writer marked the task `FAILED`, so an LLM outage would have
   stopped every follow-up. Fix: `FallbackChainGenerator` tries the next
   writer and records why each one failed (`test_chain_falls_back_*`).
2. **The worker could send but not learn.** `FollowUpOutcome` was always
   `UNKNOWN`, so there was no way to tell whether the Goal was being met.
   Fix: `outcomes.py` attribution plus Definition of Done.
3. **Template grammar.** Reading the traces showed "1 item … They are
   still available" and "for your festive". Fixed and covered by a
   regression test.
4. **22 older tests were failing** (shopper agent, checkout, audit trail)
   because the API had changed (e.g. "recommendation is not consent": plans
   now return recommendations, not auto-selected products). Tests updated to
   the intended behaviour. This uncovered one real bug: when the budget was
   missing, the agent reported stage `INTENT_PARSED` with no message. It now
   returns `BUDGET_REQUIRED` with an explanation.
5. **The frontend production build was failing** on type errors in two
   existing files. Fixed.
6. **The first real model comparison returned 0% for both LLMs.** The
   provider SDKs read `GOOGLE_API_KEY` / `GROQ_API_KEY` from the process
   environment, but the app's settings only load their own fields from
   `.env`, so the keys never reached the SDKs. Fix: the LLM writer loads
   `.env` before creating the model (`test_llm_generator_loads_provider_keys_from_dotenv`).
7. **Windows encoding.** On Windows the scripts crashed writing ✅ and ₹ to
   files (default cp1252). All generated files are now written as UTF-8.
8. **Supabase transaction pooler.** Starting a run against Supabase on port
   6543 returned 500 with `DuplicatePreparedStatement`: psycopg prepares a
   query after it repeats 5 times, and the transaction pooler can move the next
   query to another server connection. Fix: `prepare_threshold=None` for the
   app and test engines (details in [LEARNING_NOTE.md](LEARNING_NOTE.md)).

## 5. Limitations

* **No causal measurement.** Conversion is last-touch: "bought within 7 days
  of a reminder". Some of these customers would have bought anyway.
* **Synthetic everything.** 11 hand-made customers designed to hit edge
  cases. Real data will have messier names, duplicate customers and partial
  carts.
* **English only.** Eko's merchants and customers often prefer Hindi or
  other local languages, and the guardrail regexes are English-only.
* **Simulated channel.** No real WhatsApp Business API: no delivery receipts,
  no template-approval rules, no inbound replies.
* **Single merchant, single process.** There is no tenant column. Row locks
  make concurrent API calls safe, but there is no background scheduler. Retries
  happen when `execute` is called (button, cron or startup).
* **The merchant key is one shared secret.** This is fine for a demo, but
  real use needs per-user auth.
* **LLM comparison is small** (4 contexts, free tiers, one run). LLMs can
  still make soft claims ("our latest collection") that the pattern-based
  guardrails do not check (see section 3).
* **Guardrails are pattern-based.** They catch the phrases they know
  ("discount", "%", "hurry"…), not every possible pressure tactic.

## 6. Improvements, in priority order

1. **Holdout group for real lift.** Randomly hold back about 20% of eligible
   customers (`SKIPPED: HOLDOUT`) and compare their purchase rate with the
   messaged group. This is the only way to know if reminders cause sales.
2. **Field test with 3–5 real merchants** in approval-only mode to validate
   assumptions A1–A5 and measure merchant review time.
3. **Hindi and Hinglish** templates, plus multilingual guardrails.
4. **Larger LLM comparison** (more contexts, a local Ollama model for full
   privacy, cost with real prices), add a guardrail for claims about new or
   latest stock, and let merchant edit rates decide whether to keep an LLM
   in the loop at all.
5. **Real channel adapter** behind the same tool interface (WhatsApp
   Business templates), with delivery and reply webhooks feeding outcomes.
6. **Scheduler** (cron or a small loop) for due retries and attribution.
7. **Low-bandwidth UI:** a compact approval view for entry-level phones, with
   approve/reject that survives a dropped connection (the idempotent API
   already makes retries safe).