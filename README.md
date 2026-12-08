# OccasionCart AI: Growth Worker for micro-entrepreneurs

OccasionCart is a catalogue-and-checkout app for a small fashion-accessories
seller. This repository extends it with an **Autonomous AI Growth Worker**:
it takes a measurable business Goal (recover abandoned carts, or bring back
inactive buyers), finds the customers worth contacting, drafts a short
follow-up from real store data, **waits for the merchant's approval**, sends it
through a (simulated) WhatsApp tool, and measures whether a purchase followed.

> All customers, messages and purchases are **synthetic**. No real customer
> data, payment credentials or banking data are used. The messaging provider is
> simulated.

**Demo video (4 min):** [Watch on Google Drive](https://drive.google.com/file/d/103ggG_96vz6wBLlE9-_kttaxIdcLJxCh/view?usp=sharing): a full run, merchant approval and rejection, a guardrail block, a price change caught before sending (STALE), and a tool outage with retry.

![Growth Worker UI](docs/images/growth_worker_ui.png)

## What it does, in one run

1. **Decide (code):** 11 deterministic rules: consent, phone, cooldown, cart age, stock, price freshness, already-bought, inactivity, duplicate task. Every skip is explained.
2. **Understand (code):** builds the customer's context from orders, cart (live vs saved price), follow-up history and memory, and lists what it does **not** know.
3. **Write (LLM or template):** an optional LLM writes 2–3 sentences from a minimised fact sheet. Output is checked by guardrails (no invented discounts, urgency or prices). If the LLM fails, it falls back to a labelled template.
4. **Ask (human):** the merchant approves, edits or rejects each draft.
5. **Act (code):** right before sending, re-checks price, stock and cart. Sends once (idempotency key), with retries and backoff.
6. **Measure (code):** attributes purchases within 7 days, updates memory, and reports the funnel, conversion and Definition of Done.
7. **Recover:** all state is in PostgreSQL. After a crash or restart it resumes without sending anything twice.

## Results so far (synthetic)

| | |
|---|---|
| Tests | 214 passing (112 for the growth worker) |
| Scenarios | 1 success + 8 adverse, all passing: price change, stock-out, tool outage, crash and restart, pause/resume, unauthorised actions, missing or contradictory data, LLM unavailable |
| Model comparison | Template vs Gemini (hosted) vs GPT-OSS-20B on Groq (open-weight): all replies passed guardrails; Groq 12/12, Gemini 9/12 (3 timeouts; in the worker these fall back to the template). Both models hinted at "new stock" the shop has no data for ([EVALUATION.md §3](docs/EVALUATION.md#3-inference-comparison)) |
| Business impact | **Not measured.** Needs real merchants and a holdout group |

## Documentation

| Document | Contents |
|---|---|
| [docs/REQUIREMENTS_CHECKLIST.md](docs/REQUIREMENTS_CHECKLIST.md) | **Every requirement from the assignment, mapped to evidence and a way to verify it** |
| [docs/BUSINESS_GOAL.md](docs/BUSINESS_GOAL.md) | Entrepreneur, problem, Goal, metrics, Definition of Done, assumptions to validate |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Components, state machine, harness, context, inference choices, data model, agent coordination, human handoffs |
| [docs/WORKFLOW.md](docs/WORKFLOW.md) | **Setup and reproduction**, merchant workflow, API, permissions, recovery runbook, configuration |
| [docs/EVALUATION.md](docs/EVALUATION.md) | Scenario results, tests, model comparison, problems found, limitations, improvements |
| [docs/traces/](docs/traces) | Execution traces for every scenario (generated) |
| [docs/LEARNING_NOTE.md](docs/LEARNING_NOTE.md) | Learning note: connection poolers and prepared statements |
| [docs/writing/](docs/writing) | Entrepreneur story, technical blog, product description, LinkedIn post, writing process |
| [docs/CONTRIBUTION.md](docs/CONTRIBUTION.md) | My personal contribution and how I used AI coding assistants |

## Quick start

```bash
# backend
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env            # set DATABASE_URL and TEST_DATABASE_URL
alembic upgrade head
python -m scripts.seed_products && python -m scripts.seed_growth_demo
uvicorn app.main:app --reload

# frontend (new terminal)
cd frontend && npm install && npm run dev
# open http://localhost:3000/merchant/growth

# verify
cd backend && python -m pytest && python -m scripts.run_scenarios
```

Full instructions, including Windows and Supabase notes: [docs/WORKFLOW.md](docs/WORKFLOW.md).

## Tech

FastAPI · SQLAlchemy 2 · PostgreSQL (JSONB) · Alembic · LangChain
`init_chat_model` (any provider: Gemini, Groq-hosted open-weight, local Ollama) ·
LangGraph (shopper agent) · Next.js 16 · Razorpay **Test Mode** (shopper checkout only).

---

## Earlier work in this repository

Before the Growth Worker, I built OccasionCart as a solo project for a Razorpay
hackathon (original repository:
[Nidhi010805/OccasionCart_AI](https://github.com/Nidhi010805/OccasionCart_AI)).
Those parts are still here and unchanged, apart from the fixes listed in
[EVALUATION.md §4](docs/EVALUATION.md#4-problems-found-and-fixed-while-building):

* **Shopper agent** (LangGraph): turns an occasion, budget and preferences into
  recommendations from the real catalogue. It recommends; the shopper chooses.
  Checkout requires approval of the exact cart version and amount.
* **AI Buyer Gateway:** lets an external AI agent buy within limits: a
  structured catalogue, deterministic quotes, explicit authorisation, a
  server-enforced spending ceiling, and a price and stock re-check before
  execution (`409 QUOTE_CHANGED` instead of spending).
* **Payments:** Razorpay **Test Mode** only, with server-side signature
  verification.
* **Merchant analytics and audit trail:** revenue, conversion, cross-sell and
  recovery metrics computed from recorded events, plus a log of every
  session, cart, approval, checkout and payment action.

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/v1/commerce/manifest` | Discover merchant capabilities and safety contract |
| `GET` | `/api/v1/commerce/catalog` | Read the agent-ready catalogue |
| `POST` | `/api/v1/commerce/quote` | Create a bounded, deterministic quote |
| `POST` | `/api/v1/commerce/execute` | Execute an explicitly authorised quote |