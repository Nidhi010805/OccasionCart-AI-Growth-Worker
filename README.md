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
| Model comparison | Template vs Gemini (hosted) vs GPT-OSS-20B on Groq (open-weight): all replies passed guardrails; Groq 12/12, Gemini 9/12 (3 timeouts; in the worker these fall back to the template) ([EVALUATION.md §3](docs/EVALUATION.md#3-inference-comparison)) |
| Business impact | **Not measured.** Needs real merchants and a holdout group |

## Documentation

| Document | Contents |
|---|---|
| [docs/REQUIREMENTS_CHECKLIST.md](docs/REQUIREMENTS_CHECKLIST.md) | **Every requirement from the assignment, mapped to evidence and a way to verify it** |
| [docs/BUSINESS_GOAL.md](docs/BUSINESS_GOAL.md) | Entrepreneur, problem, Goal, metrics, Definition of Done, assumptions to validate |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Components, state machine, harness, context, inference choices, data model, agent coordination, human handoffs |
| [docs/WORKFLOW.md](docs/WORKFLOW.md) | **Setup and reproduction**, merchant workflow, API, permissions, recovery runbook, configuration |
| [docs/EVALUATION.md](docs/EVALUATION.md) | Scenario results, tests, model comparison, bugs found, limitations, improvements |
| [docs/traces/](docs/traces) | Execution traces for every scenario (generated) |
| [docs/LEARNING_NOTE.md](docs/LEARNING_NOTE.md) | Learning note |
| [docs/writing/](docs/writing) | Entrepreneur story, technical blog, product description, LinkedIn post, writing process |
| [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md) | Script for the demo video |
| [docs/CONTRIBUTION.md](docs/CONTRIBUTION.md) | Personal contribution and use of AI coding assistants |

## Quick start

```bash
# backend
cd backend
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

Full instructions: [docs/WORKFLOW.md](docs/WORKFLOW.md).

## Tech

FastAPI · SQLAlchemy 2 · PostgreSQL (JSONB) · Alembic · LangChain
`init_chat_model` (any provider: Gemini, Groq-hosted open-weight, local Ollama) ·
LangGraph (shopper agent) · Next.js 16 · Razorpay **Test Mode** (shopper checkout only).

---

# Earlier work in this repository: shopper agent and AI Buyer Gateway

The sections below describe the parts of OccasionCart that existed before the
Growth Worker. They are unchanged except for bug fixes listed in
[EVALUATION.md §4](docs/EVALUATION.md#4-problems-found-and-fixed-while-building).


OccasionCart is an agentic-commerce demo built for the **AI Growth & Agentic Commerce** theme.

It has two connected surfaces:

1. A conversational shopper agent that turns **occasion + budget + preferences** into a real merchant cart, supports refinements and cross-sells, requires explicit approval, then checks out through Razorpay Test Mode.

2. An **AI Buyer Gateway** that makes the merchant machine-transactable through a structured catalog, bounded quotes, explicit delegated authorization, and a Razorpay Test Mode order handoff.

---

## Why It Meets the Bar

Every money action is **explainable, bounded, and gated**:

* Prices are integer paise from real catalog rows; the agent does not invent products or prices.
* Cart mutations are checked for product activity, stock, quantity, and session budget.
* Human checkout requires approval of the exact cart version and amount.
* AI-buyer checkout requires `buyer_authorized=true`, an exact deterministic `quote_id`, and a server-enforced `max_amount_paise` ceiling.
* Execution re-computes price and stock immediately before creating an order.
* A changed quote returns `409 QUOTE_CHANGED` instead of spending.
* Razorpay Test Mode order creation happens only after checkout validation.
* Payment completion requires server-side Razorpay signature verification.
* Session, agent, cart, approval, checkout, recovery, cross-sell, and payment events are available in the merchant audit trail.

---

## AI Growth Impact

OccasionCart connects AI-assisted shopping to measurable merchant outcomes.

The merchant analytics dashboard surfaces:

* **Verified Revenue**
* **AI-Driven Revenue Added**
* **Cross-Sell Acceptance**
* **Approved Cart Value**
* **Average Approved Cart Value**
* **Recovered Cart Value**
* **Checkout Conversion**
* **Paid Orders**
* **Order Payment Rate**
* **Approval Invalidations**

These metrics are measured from real commerce events rather than estimated revenue uplift.

AI-driven added revenue is tied to **customer-approved AI cross-sells**, while recovered cart value is tied to successful recovery events.

This creates a measurable growth loop:

**AI recommendation → customer approval → commerce event → revenue impact**

---

## Conversational Shopping Flow

The customer provides:

* Occasion
* Budget
* Preferences

The AI agent then uses the merchant's real catalog to create a relevant cart.

The shopper can:

1. Review AI-selected products.
2. Refine the recommendations.
3. Accept or reject optional cross-sells.
4. Review the final cart.
5. Explicitly approve the exact cart.
6. Continue to checkout.
7. Complete payment through Razorpay Test Mode.

The AI assists the shopping journey while final purchase control remains with the customer.

---

## AI Buyer Gateway

Open the merchant portal and select:

**AI Buyer Gateway**

The live manifest describes the machine interface and its safety contract.

### Discover Capabilities

```http
GET /api/v1/commerce/manifest
```

### Read Agent-Ready Catalog

```http
GET /api/v1/commerce/catalog
```

Only active, in-stock products are returned in a predictable structured shape.

### Create a Bounded Quote

```http
POST /api/v1/commerce/quote
```

Example:

```json
{
  "items": [
    {
      "sku": "JEW-KUNDAN-001",
      "quantity": 1
    },
    {
      "sku": "CLUTCH-PEARL-001",
      "quantity": 1
    }
  ],
  "max_amount_paise": 600000
}
```

The quote is created from authoritative merchant catalog data and is bounded by the requested maximum amount.

### Execute an Authorized Quote

```http
POST /api/v1/commerce/execute
```

Execution requires:

* Explicit `buyer_authorized=true`
* A valid deterministic `quote_id`
* A server-enforced `max_amount_paise`
* Successful price and stock revalidation

If commerce state has changed, the system fails safely instead of silently spending.

---

## Safe Agentic Commerce

### Catalog-Grounded

The agent works with real merchant catalog products and prices rather than inventing products or monetary values.

### Budget-Bounded

Cart operations and AI-buyer transactions operate within explicit budget limits.

### Human-Gated

Human checkout requires explicit approval of the exact cart version and amount.

### Agent-Gated

AI-buyer execution requires explicit delegated authorization and a maximum spending ceiling.

### Revalidated Before Execution

Price and stock are checked again before an order is created.

A stale quote fails with:

```text
409 QUOTE_CHANGED
```

### Payment Verified

Razorpay Test Mode orders are created only after checkout validation.

Payment completion requires server-side Razorpay signature verification.

---

## Audit & Explainability

Important commerce actions are visible through the merchant audit trail.

This includes events related to:

* Shopping sessions
* Agent actions
* Cart mutations
* Customer approvals
* Cross-sells
* Checkout
* Recovery
* AI-buyer authorization
* Payments

This makes the agentic-commerce workflow observable and explainable to the merchant.

---

## Merchant Analytics

The merchant dashboard provides visibility into both growth and commerce health.

### Growth Metrics

* Verified Revenue
* AI-Driven Revenue Added
* Cross-Sell Acceptance
* Approved Cart Value
* Recovered Cart Value

### Conversion Metrics

* Shopping Sessions
* Carts Created
* Orders
* Paid Orders
* Checkout Conversion
* Order Payment Rate

### Commerce Health

* Checkout Blocks
* Recovery Required
* Payment Failures
* Approval Invalidations

### Business Insights

* Top shopping occasions
* Paid cart categories
* Recent shopping sessions
* Recent orders

---

## End-to-End Human Shopping Flow

```text
Occasion + Budget + Preferences
              ↓
       AI Shopping Agent
              ↓
       Merchant Catalog
              ↓
 Catalog-Backed Recommendations
              ↓
          Real Cart
              ↓
   Optional AI Cross-Sell
              ↓
       Customer Review
              ↓
      Explicit Approval
              ↓
 Pre-Checkout Revalidation
              ↓
    Razorpay Test Mode
              ↓
      Verified Payment
              ↓
 Merchant Analytics + Audit
```

---

## Agentic Buyer Flow

```text
External AI Buyer
        ↓
Commerce Manifest
        ↓
Structured Catalog
        ↓
Bounded Quote
        ↓
Delegated Authorization
        ↓
Server Revalidation
        ↓
Execute Purchase
        ↓
Razorpay Test Mode Order
        ↓
Audit Trail
```

---

## Key Features

### Shopper

* Conversational AI shopping
* Occasion-aware recommendations
* Budget-aware cart creation
* Catalog-backed products
* Cart refinement
* Optional AI cross-sells
* Explicit customer approval
* Checkout recovery
* Razorpay Test Mode checkout

### Merchant

* Verified revenue analytics
* AI-driven added revenue
* Cross-sell acceptance metrics
* Approved cart value
* Recovered cart value
* Checkout conversion analytics
* Category performance
* Occasion insights
* Recent sessions and orders
* Detailed audit trail

### Agentic Commerce

* Machine-readable commerce manifest
* Agent-ready structured catalog
* Deterministic bounded quotes
* Explicit delegated authorization
* Maximum-spend enforcement
* Price and stock revalidation
* Safe `QUOTE_CHANGED` failure
* Razorpay Test Mode order handoff
* Auditable AI commerce actions

---

## Core Commerce APIs

| Method | Endpoint                    | Purpose                                            |
| ------ | --------------------------- | -------------------------------------------------- |
| `GET`  | `/api/v1/commerce/manifest` | Discover merchant capabilities and safety contract |
| `GET`  | `/api/v1/commerce/catalog`  | Read the agent-ready merchant catalog              |
| `POST` | `/api/v1/commerce/quote`    | Generate a bounded deterministic quote             |
| `POST` | `/api/v1/commerce/execute`  | Execute an explicitly authorized quote             |

---

## Why OccasionCart Fits AI Growth & Agentic Commerce

OccasionCart combines **AI-driven growth** with **safe agentic transactions**.

### AI Growth

The shopping agent can help increase merchant value through:

* Relevant product discovery
* Customer-approved cross-sells
* Cart recovery
* Better guided checkout
* Measurable revenue analytics

Instead of claiming hypothetical uplift, the dashboard connects AI actions to authoritative commerce events.

### Agentic Commerce

The AI Buyer Gateway allows an external AI buyer to:

**discover → inspect → quote → authorize → execute**

while remaining constrained by:

* Real catalog data
* Stock availability
* Deterministic quotes
* Maximum-spend limits
* Explicit authorization
* Server-side revalidation
* Payment controls
* Audit events

---

## Design Principles

OccasionCart follows four core principles:

1. **AI should drive measurable commerce outcomes.**
2. **Agents should operate inside explicit financial boundaries.**
3. **Customers should retain final purchase control.**
4. **Important AI-commerce actions should be explainable and auditable.**

---

## Demo Flow

For the hackathon demo:

1. Start an occasion-shopping session.
2. Enter occasion, budget, and preferences.
3. Show AI-generated catalog-backed recommendations.
4. Create the cart.
5. Demonstrate an optional AI cross-sell.
6. Accept the cross-sell.
7. Explicitly approve the cart.
8. Continue to Razorpay Test Mode checkout.
9. Show the merchant analytics dashboard.
10. Highlight **AI-Driven Revenue Added**.
11. Show **Verified Revenue**, recovery, and conversion metrics.
12. Open the merchant audit trail.
13. Open **AI Buyer Gateway**.
14. Demonstrate manifest → catalog → quote → authorized execution.

The complete story is:

**AI discovery → intelligent cart → customer-approved growth → controlled transaction → payment → measurable revenue → auditable agentic commerce**

---

## Track

**Track 01 — AI Growth & Agentic Commerce**

---

## Project Status

OccasionCart AI is a hackathon-ready working prototype demonstrating AI-assisted shopping, measurable merchant growth, controlled checkout, and bounded agent-to-merchant commerce.

---

# OccasionCart AI

### From AI recommendations to safe, measurable, and auditable commerce.