# Growth Worker architecture

This document explains how the AI Growth Worker is built and why. For setup and
day-to-day use, see [WORKFLOW.md](WORKFLOW.md). For results, see
[EVALUATION.md](EVALUATION.md).

![Architecture](images/architecture.png)

## 1. The job in one paragraph

A small shop owner has customers who leave items in their cart and customers who
stop buying. The worker takes one **Goal** at a time
(`RECOVER_ABANDONED_CARTS` or `INCREASE_REPEAT_PURCHASES`). It checks every
customer against fixed rules, drafts a short WhatsApp-style follow-up for the
ones who qualify, and **waits for the merchant to approve, edit or reject each
draft**. It sends only approved messages, checks again just before sending that
nothing has changed, and later measures whether the customer bought. Every
step is written to Postgres, so the worker can stop at any point, including a
crash, and pick up again without sending anything twice.

## 2. Components

```mermaid
flowchart TB
  UI["Merchant UI · Next.js /merchant/growth<br/>approval queue · metrics · execution log"]
  API["FastAPI /api/v1/growth/* · X-Merchant-Key"]
  UI <--> API
  API --> E

  subgraph W["GrowthWorker · deterministic state machine"]
    direction TB
    E["1 · Eligibility rules (code)"] --> C["2 · Context + memory (code)"]
    C --> G["3 · Message writer<br/>LLM primary → LLM secondary → template"]
    G --> GR["4 · Guardrails (code)"]
    GR --> A{{"5 · Merchant approval<br/>HUMAN"}}
    A -->|approved| S["6 · Re-check price / stock / cart (code)"]
    S --> T["7 · Messaging tool · SIMULATED WhatsApp<br/>idempotent, retries with backoff"]
    T --> O["8 · Outcome attribution (code)"]
  end

  G -. "fact sheet only" .-> LLM[("LLM providers")]
  W <==> DB[("PostgreSQL · one database<br/>records · JSONB snapshots · events · memory")]
```

| Module | Responsibility | LLM involved? |
|---|---|---|
| `services/growth/eligibility.py` | Who qualifies, and why or why not (11 rules, all evaluated, all reported) | No |
| `services/growth/context.py` | What is actually known about the customer: profile, purchases, cart with live prices, follow-up history, memory, **data gaps** and **contradictions** | No |
| `services/growth/llm_generator.py` | Writes the wording of one message from a minimised fact sheet; falls back primary → secondary → template | Yes (optional) |
| `services/growth/guardrails.py` | Rejects discount/coupon/sale claims, urgency claims, rupee amounts not in the data, empty or over-long text. Applies to LLM output **and** merchant edits. Does not yet catch claims about new or latest stock (found in the model comparison) | No |
| `services/growth/approval.py` | The only code path that makes a task sendable. Row-locked. Records who decided and when | No |
| `services/growth/worker.py` | State machine: draft → await approval → re-check → send → retry/backoff → done; pause/resume; crash recovery | No |
| `services/growth/messaging_tool.py` | Simulated provider. Re-checks approval, consent and phone. Idempotency key unique in the DB | No |
| `services/growth/outcomes.py` | Attribution of purchases to sent messages; metrics; Definition of Done | No |
| `services/growth/simulate.py` | Synthetic world changes for demos and tests (price, stock, purchase, opt-out) | No |
| `api/growth.py` | HTTP API; `/growth/dev/*` only in development | No |

## 3. Task state machine

```mermaid
stateDiagram-v2
  [*] --> SKIPPED: rules failed
  [*] --> PROPOSED: eligible
  PROPOSED --> AWAITING_APPROVAL: drafted
  PROPOSED --> FAILED: no writer succeeded
  AWAITING_APPROVAL --> APPROVED: merchant approves
  AWAITING_APPROVAL --> REJECTED: merchant rejects
  APPROVED --> REJECTED: merchant rejects
  APPROVED --> STALE: data changed
  APPROVED --> SENDING: saved before tool call
  SENDING --> SENT: delivered
  SENDING --> RETRYING: temporary error
  RETRYING --> SENDING: wait
  SENDING --> FAILED: retries used up
  SENT --> [*]: outcome measured
```

Labels in short: *drafted* = message written and guardrails passed;
*data changed* = price, stock, cart status or a purchase changed since
drafting; *temporary error* = transient failure with attempts left (waits
30 s, then 60 s; after 3 attempts the task is FAILED); *outcome measured* = CONVERTED, NO_CONVERSION or OPTED_OUT.

Why `SENDING` is committed **before** the tool call: if the process dies
mid-send, startup recovery (`recover_interrupted`) finds the `SENDING` row and
moves it to `RETRYING`. The retry uses the same idempotency key
(`task:<id>:send`, `UNIQUE` in `outbound_messages`), so a message that was in
fact delivered is recognised and not sent again
(see [trace](traces/crash_and_restart.md)).

## 4. Harness engineering

| Requirement | How it is met | Evidence |
|---|---|---|
| Tool execution | `SimulatedMessagingTool.send` behind an interface a real WhatsApp Business provider could implement | `test_growth_core.py` |
| Permissions | `X-Merchant-Key` on every `/growth` route; fails closed (503) outside development if no key is configured; dev simulation routes return 404 outside development | `test_growth_foundation.py`, `test_api_dev_routes_hidden_outside_development` |
| Approvals | Only `approval.approve()` sets `APPROVED` + `decided_by` + `decided_at`. The worker **and** the tool both refuse tasks without that record | [unauthorised_action trace](traces/unauthorised_action.md) |
| Persistent state | Runs, tasks, messages, events and memory are all Postgres rows. Nothing needed to resume is in memory | [crash_and_restart trace](traces/crash_and_restart.md) |
| Retries | Transient failures → `RETRYING` with exponential backoff, capped by `GROWTH_MAX_ATTEMPTS` | [tool_outage trace](traces/tool_outage.md) |
| Logging | Append-only `worker_events` (who, what, level, data) for every decision, edit, send attempt and outcome | `docs/traces/*.md` |
| Failure recovery | `recover_interrupted()` runs on API startup and via `POST /growth/recover`; idempotent | `test_restart_scenario_no_duplicates_and_pending_untouched` |
| Human intervention | `AWAITING_APPROVAL` is a durable pause point. Pausing a run stops drafting and sending; resume continues where it left off | [pause_resume trace](traces/pause_resume.md) |
| No duplicate actions | One task per customer+cart per run (`UNIQUE(run_id, task_key)`), no new task while one is in flight, unique send key, follow-up cooldown | `test_second_run_does_not_duplicate_opportunity` |

## 5. Context engineering

* **Retrieval.** `build_context` loads only this customer's rows: profile,
  orders (oldest to newest), the latest open cart with **live** product price
  and stock next to the snapshot, follow-up history and memory.
* **Unreliable information is labelled, not hidden.** `data_gaps`
  (`MISSING_NAME`, `MISSING_PHONE`, `NO_CONSENT_RECORD`,
  `NO_PURCHASE_HISTORY`, `NO_PREFERENCE_DATA`) and `contradictions`
  (`CART_ITEM_ALREADY_PURCHASED`, `CART_TOTAL_MISMATCH`). A contradiction
  skips the customer. A gap changes the wording: no name means "Hi!".
* **No unsupported recommendations.** Preferences come only from past order
  categories. The store has no discount data, so the recommendation always
  says `discount: null` and the guardrails reject any discount wording.
* **Memory.** `customer_memory` stores facts derived from recorded events
  only: `last_followup`, `last_rejection` (with the merchant's reason) and
  `last_outcome`. It is never written from model output.
* **Freshness is checked twice.** Once when drafting (eligibility rules
  `STALE_PRICE` and `ITEM_UNAVAILABLE`) and again right before sending
  (`_staleness`), because the merchant may approve hours later.

## 6. Inference engineering: code vs LLM

| Decision | Done by | Why |
|---|---|---|
| Who to contact, consent, cooldown, cart age | Code | Must be explainable, repeatable and testable. A wrong answer here is a privacy or spam problem |
| Is the price/stock still valid? | Code | Exact comparison of integers, so an LLM adds only risk |
| Which products to mention, which amounts | Code (fact sheet) | Prevents invented products and prices |
| Discount or offer | Code: always none | The store has no discount data |
| Wording of a 2–3 sentence message | LLM (optional) or template | The only place where language quality matters |
| Is the wording safe? | Code (guardrails) | The model's output is treated as untrusted input |
| Did it work? | Code (attribution) | Measured from orders, never estimated by a model |

**Model comparison.** `scripts/compare_generators.py` runs every configured
writer on the same synthetic contexts and reports success rate, guardrail pass
rate, grounding (mentions a real cart item), name safety, latency, cost (from
the prices you pass in) and where the data goes. Current results and the
reasoning are in [EVALUATION.md](EVALUATION.md#3-inference-comparison).

**Privacy.** The model receives a fact sheet with first name, product names,
rupee totals, occasion and past categories. It never receives phone numbers,
emails, customer ids, surnames or addresses (`test_fact_sheet_never_contains_contact_details`).
A local open-weight model through Ollama keeps even that on the machine.

**When deterministic code wins.** In this problem, almost always. The
template is free, instant, cannot hallucinate and passed 100% of checks.
In my comparison, both LLMs also passed every guardrail and wrote more
natural messages, but Gemini timed out on 3 of 12 calls and both models
invited a repeat customer to see "our latest collection" or "what's new",
which the store has no data for. An LLM earns its place only if merchants
approve more of its messages with fewer edits. The metrics already record
the approval rate, the edit rate and which writer drafted each message
(`generated_by`); breaking the rates down per writer is the next step.

## 7. Data architecture (one PostgreSQL database)

In my setup the database is PostgreSQL hosted on Supabase, reached through its
transaction pooler, which is why prepared statements are disabled in the
connection settings (see [LEARNING_NOTE.md](LEARNING_NOTE.md)).

```mermaid
erDiagram
  products ||--o{ abandoned_cart_items : "in"
  customers ||--o{ customer_orders : places
  customers ||--o{ abandoned_carts : leaves
  abandoned_carts ||--o{ abandoned_cart_items : contains
  customers ||--o{ follow_up_history : receives
  customers ||--o{ customer_memory : "remembered as"
  worker_runs ||--o{ worker_tasks : plans
  worker_tasks }o--|| customers : targets
  worker_tasks }o--o| abandoned_carts : about
  worker_tasks ||--o| outbound_messages : sends
  worker_runs ||--o{ worker_events : logs
  worker_tasks ||--o{ worker_events : logs
```

| Kind of information | Where it lives | Used for |
|---|---|---|
| Structured business records | `products`, `customer_orders`, `abandoned_carts(_items)`, `customers` | Rules, live price/stock checks, attribution |
| Documents | `worker_tasks.context_snapshot`, `recommendation`, `eligibility` (JSONB), message text | Exactly what the worker knew and why, frozen at drafting time |
| Customer relationships | Foreign keys customer → orders → products; customer → carts → items; `follow_up_history` | Purchase-after-abandon contradictions, cooldown, preferences |
| Execution history | `worker_runs`, `worker_tasks`, `worker_events`, `outbound_messages` | Resume, audit, traces, metrics |
| Memory | `customer_memory` (key → JSONB) | Rejections and outcomes carried into the next run |
| Semantic information | **Not yet.** Category counts from orders stand in for "preferences" | See below |

**Why no vector store yet.** With 600 catalog products and structured
categories, exact SQL answers every question the worker asks. The first real
need for embeddings will be **free-text customer replies** on WhatsApp
("is the red one available in M?") and **"similar product" substitutions**
when a cart item sells out. Both fit in the same database with `pgvector`,
so it would still be one database.

## 8. Agent coordination: why one state machine

The worker has specialised roles: rules analyst, context retriever, copywriter,
compliance checker, dispatcher and outcome analyst. Only the copywriter needs
language ability. The roles are therefore **modules that share state through
database rows**, coordinated by one deterministic state machine, rather than
several LLM agents talking to each other.

Reasons:

1. **Auditability.** A merchant (or Eko) can read why each customer was
   chosen. A chain of LLM agents passing messages would make this harder.
2. **Failure modes.** Each extra LLM hop adds latency, cost and a new way to
   be wrong. Here, a failure in the one LLM step falls back to a template and
   the run continues ([trace](traces/llm_unavailable.md)).
3. **Shared state is already the database.** Handoffs between roles,
   including the human handoff (`AWAITING_APPROVAL`), are status changes on a
   row, so there is no extra protocol to keep consistent.

The shopper side of OccasionCart *does* use a LangGraph graph
(`app/ai/graph.py`: parse intent → plan look → build cart), because there the
steps depend on what an LLM understood from free text.

**When I would add agents:** handling inbound customer replies (classify,
then answer or escalate), or a planner that chooses *which* goal to pursue
this week from the metrics. Each would still hand off through the same task
table and approval gate.

## 9. Human handoffs

| Situation | What the worker does | What the human sees |
|---|---|---|
| Draft ready | Stops at `AWAITING_APPROVAL` | Draft, reason, cart value, rule checks, data gaps, who wrote it |
| Merchant edits | Guardrails check the edit; `MESSAGE_EDITED` logs before/after | 422 with the violation if the edit invents a discount |
| Price/stock changed after approval | `STALE`, nothing sent | Exact change, e.g. `<product> price changed <old>-><new> paise` |
| Provider down | Retries with backoff; `FAILED` after the cap | Task with `last_error` and attempt count |
| Contradictory data | `SKIPPED` with `CONTRADICTORY_DATA` | Which items were already bought |
| Restart | Resumes automatically; never touches `AWAITING_APPROVAL` | `RUN_RECOVERED` events |

## 10. What is simulated

* All customers (`DEMO-*`, `is_synthetic=true`, phone numbers are invalid
  placeholders) and their purchases (`SIM-*` orders).
* The messaging provider: "sending" writes an `outbound_messages` row with
  `is_simulated=true`. No real WhatsApp or SMS is sent.
* The product catalog is the project's own synthetic catalog.
* No payment credentials or banking data are used by the Growth Worker.