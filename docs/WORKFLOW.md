# Growth Worker: setup, workflow and recovery

This guide lets another developer reproduce the worker from a fresh clone.
Architecture and design reasons are in [ARCHITECTURE.md](ARCHITECTURE.md).

## 1. Prerequisites

* Python 3.12+
* PostgreSQL 14+ (local, Docker or Supabase). Use **two databases**: one for
  the app and one for tests, because the tests drop every table. With
  Supabase, use two separate projects.
* Supabase's transaction pooler (port 6543) works: prepared statements are
  disabled in the connection settings for exactly this reason (see
  [LEARNING_NOTE.md](LEARNING_NOTE.md)).
* Node.js 20+ (for the merchant UI)
* Optional: an API key for one hosted LLM, and/or [Ollama](https://ollama.com)
  for a local open-weight model.

```bash
# Example with Docker
docker run -d --name oc-pg -e POSTGRES_PASSWORD=pg -p 5432:5432 postgres:16
docker exec oc-pg psql -U postgres -c "CREATE DATABASE occasioncart;" -c "CREATE DATABASE occasioncart_test;"
```

## 2. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
pip install -r requirements-llm.txt                   # optional: Groq / Ollama writers
cp .env.example .env
```

Edit `.env`:

```ini
APP_ENV=development
DATABASE_URL=postgresql+psycopg://postgres:pg@localhost:5432/occasioncart
TEST_DATABASE_URL=postgresql+psycopg://postgres:pg@localhost:5432/occasioncart_test
GROWTH_API_KEY=            # leave empty in development; REQUIRED anywhere else
```

On Windows PowerShell, if activating the virtual environment fails with
"running scripts is disabled", run
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

```bash
alembic upgrade head                      # all tables, including growth worker
python -m scripts.seed_products           # synthetic 600-product catalogue
python -m scripts.seed_growth_demo        # 11 synthetic DEMO-* customers
uvicorn app.main:app --reload             # http://127.0.0.1:8000/docs
```

On startup, the log shows
`Growth worker startup recovery: {'tasks_recovered': 0, ...}`. That is the
crash-recovery step (section 6).

## 3. Frontend

```bash
cd frontend
npm install
echo "NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000/api/v1" > .env.local
npm run dev                               # http://localhost:3000/merchant/growth
```

## 4. Tests, scenarios, comparison

```bash
cd backend
python -m pytest                          # 214 tests
python -m scripts.run_scenarios           # 9 scenarios, writes docs/traces + docs/eval
python -m scripts.seed_growth_demo --reset
python -m scripts.compare_generators      # template only
python -m scripts.compare_generators --models google_genai:<model> groq:<model> --repeats 3 \
    --price google_genai:<model>=<usd_in_per_1M>,<usd_out_per_1M>
```

* Tests take about 15 seconds on a local PostgreSQL and about 12 minutes on
  a remote Supabase database, because every query crosses the network.
* `run_scenarios` resets the synthetic customers before each scenario and
  restores any product price or stock it changed. It also resets them at the
  end, so it clears any runs you made in the UI.
* Run `seed_growth_demo --reset` before `compare_generators`. Customers with
  an open task from an earlier run are not eligible, and the comparison then
  has nothing to write for.
* LLM comparison needs the provider keys in `backend/.env`
  (`GOOGLE_API_KEY`, `GROQ_API_KEY`) and real model ids from each provider's
  model list. My run used `google_genai:gemini-3.6-flash` and
  `groq:openai/gpt-oss-20b`; results are in
  [eval/model_comparison.md](eval/model_comparison.md).

## 5. The merchant workflow

| Step | UI (/merchant/growth) | API |
|---|---|---|
| 1. Choose a Goal and a message writer, start a run | **Start run** | `POST /growth/runs {"goal": "RECOVER_ABANDONED_CARTS", "generator": "template"}` |
| 2. Review drafts: reason, rule checks, data gaps, who wrote it | Approval queue, **Details** | `GET /growth/runs/{id}`, `GET /growth/tasks/{id}` |
| 3. Approve, edit + approve, or reject | **Approve** / edit text / **Reject** | `POST /growth/tasks/{id}/approve {"edited_text"?}`, `/reject {"reason"?}`, `/approve-bulk` |
| 4. Send approved messages (re-checks everything first) | **Send approved** | `POST /growth/execute` |
| 5. Measure outcomes | **Measure outcomes** | `POST /growth/outcomes/attribute`, `GET /growth/metrics?run_id=` |
| Pause / resume a run | **Pause** / **Resume** | `POST /growth/runs/{id}/pause`, `/resume` |
| Inspect the log | Execution log | `GET /growth/events?run_id=` |

Generator modes: `template` (no LLM) · `primary` · `secondary` · `chain`
(primary → secondary → template). LLM modes need `GROWTH_LLM_PRIMARY` /
`GROWTH_LLM_SECONDARY` and the provider key in `.env`.

Every request needs `X-Merchant-Key: <GROWTH_API_KEY>` unless
`APP_ENV=development` and the key is empty. Outside development, a missing
key configuration returns 503 (fails closed).

### Demo controls (development only)

`/growth/dev/*` changes synthetic data so you can show failures live. These
routes return 404 when `APP_ENV` is not `development`.

| Control | API |
|---|---|
| Reset synthetic customers and undo simulated price/stock changes | `POST /growth/dev/seed?reset=true` |
| Messaging provider down / up | `POST /growth/dev/tool-outage {"failure_rate": 1.0 \| 0}` |
| Change a price | `POST /growth/dev/price {"sku", "price_paise"}` |
| Change stock | `POST /growth/dev/stock {"sku", "quantity"}` |
| Customer buys their cart | `POST /growth/dev/purchase-cart {"customer_ref"}` |
| Customer opts out | `POST /growth/dev/opt-out {"customer_ref"}` |

## 6. Permissions and safeguards (summary)

* **Who can act:** only callers with the merchant key. The actor is written into every approval or rejection event.
* **What needs a human:** every outbound message. There is no auto-approve setting.
* **What is never allowed:** contacting customers with unknown or withdrawn consent; contacting without a phone number; discounts, coupons, sales or urgency claims; rupee amounts that are not in the customer's data; a second message for the same task; a send after the price, stock or cart changed.
* **What the LLM sees:** first name, product names, rupee totals, occasion and past categories only.

## 7. Human intervention and recovery runbook

| Situation | What you see | What to do |
|---|---|---|
| Drafts waiting | Run status `AWAITING_APPROVAL` | Review the queue. Nothing is sent until you decide |
| A draft looks wrong | Wrong tone or facts | Edit, or reject with a reason (stored in memory for next time) |
| Edit rejected with 422 | `GUARDRAIL_VIOLATION` and the rule | Remove the discount, urgency or unknown amount |
| Task `STALE` | `last_error` shows what changed | Start a new run. It re-drafts with current prices |
| Task `RETRYING` | Provider error, next retry time | Click **Send approved** later, or wait for the next `execute` |
| Task `FAILED` | Retries used up, or permanent error (no consent/phone) | Fix the cause. A new run will pick the customer up |
| Server crashed or restarted | Nothing to do | On startup, `SENDING` tasks become `RETRYING` and are re-sent with the same idempotency key, so a delivered message is never sent twice. `AWAITING_APPROVAL` tasks are left for you. You can also call `POST /growth/recover` at any time; it is safe to repeat |
| Need to stop everything | | **Pause** the run. Approved tasks stay approved but are not sent until **Resume** |

## 8. Configuration reference

| Variable | Default | Meaning |
|---|---|---|
| `GROWTH_API_KEY` | empty | Merchant key; required outside development |
| `GROWTH_ABANDONED_MIN_HOURS` | 24 | Minimum cart age before a reminder |
| `GROWTH_INACTIVE_DAYS` | 60 | Inactivity threshold for repeat-purchase goal |
| `GROWTH_FOLLOWUP_COOLDOWN_DAYS` | 7 | No second follow-up inside this window |
| `GROWTH_MAX_ATTEMPTS` | 3 | Send attempts before `FAILED` |
| `GROWTH_SIM_FAILURE_RATE` | 0 | Random failure rate of the simulated provider |
| `GROWTH_LLM_PRIMARY` / `_SECONDARY` | empty | LangChain `provider:model` ids |
| `GROWTH_LLM_TIMEOUT_SECONDS` | 20 | Per-call timeout before the next writer |
| `GROWTH_ATTRIBUTION_WINDOW_DAYS` | 7 | Purchase window counted as conversion |
| `GROWTH_TARGET_CONVERSION_RATE` | 0.10 | Assumed target, reported in the Definition of Done |
| `GROWTH_RECOVER_ON_STARTUP` | true | Run crash recovery when the API starts |

## 9. Project map (growth worker)

```
backend/app/api/growth.py                 HTTP API
backend/app/services/growth/
    worker.py          state machine, execution, pause/resume, recovery
    eligibility.py     deterministic rules
    context.py         customer context, data gaps, contradictions
    memory.py          per-customer memory
    generator.py       template writer (FALLBACK_TEMPLATE)
    llm_generator.py   LLM writer, fallback chain, fact sheet
    guardrails.py      message checks
    approval.py        approve / edit / reject
    messaging_tool.py  simulated provider, idempotency
    outcomes.py        attribution, metrics, Definition of Done
    simulate.py        synthetic world changes
    events.py          execution log
backend/app/models/growth.py              tables
backend/alembic/versions/be7f96c7a59b_*   growth tables
backend/alembic/versions/c3d9e2f1a7b4_*   outcome columns
backend/scripts/seed_growth_demo.py       synthetic customers
backend/scripts/run_scenarios.py          evaluation scenarios -> traces
backend/scripts/compare_generators.py     model comparison
frontend/app/merchant/growth/page.tsx     merchant UI
```