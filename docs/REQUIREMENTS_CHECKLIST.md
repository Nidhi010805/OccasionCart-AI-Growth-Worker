# Requirements checklist

Every requirement from Eko's assignment email, where it is met, and how to
verify it yourself. Tick each box only after you have seen the expected result.

Setup for all checks: backend running (`uvicorn app.main:app --reload`),
frontend running (`npm run dev`), demo data reset
(**Reset demo data** on `/merchant/growth`, or `python -m scripts.seed_growth_demo --reset`).

Legend: **Auto** = a command proves it · **UI** = click in the browser · **Read** = open the file

---

## A. The task

| ✓ | Requirement (from the email) | Where | How to verify | Expected result |
|---|---|---|---|---|
| ☐ | Extend OccasionCart, not a new app | Whole repo | **Read** `README.md` top | Growth Worker added to the existing shopper app |
| ☐ | Worker pursues a measurable Goal (repeat purchases or abandoned carts) | `services/growth/worker.py` | **UI** Goal dropdown shows both goals | `RECOVER_ABANDONED_CARTS`, `INCREASE_REPEAT_PURCHASES` |
| ☐ | Identifies opportunities | `eligibility.py` | **UI** Start run → table | 10 evaluated, 3 eligible, 7 skipped with reasons |
| ☐ | Plans suitable interventions | `context.py`, `generator.py` | **UI** Details on DEMO-1001 | Draft mentions only real cart items and total |
| ☐ | Executes authorised actions | `messaging_tool.py` | **UI** Approve → Send approved | Status `SENT`, 1 simulated message |
| ☐ | Seeks human approval | `approval.py` | **UI** Send approved before approving | "Nothing to do." |
| ☐ | Measures results | `outcomes.py` | **UI** Customer buys cart → Measure outcomes | `CONVERTED`, ₹ value, conversion rate |

## B. "What we would like you to demonstrate"

### B1. Business Goal and customer understanding
| ✓ | Item | How to verify | Expected |
|---|---|---|---|
| ☐ | Entrepreneur defined | **Read** `docs/BUSINESS_GOAL.md` §1 | Persona, clearly labelled simulated |
| ☐ | Customer problem | §2 | 4 concrete problems |
| ☐ | Measurable Goal | §3 | Primary + secondary goal |
| ☐ | Success metrics | §4 table | Conversion, recovered value, approval/edit rate, safety |
| ☐ | Definition of Done | §4 list + **UI** Definition of Done panel | 4 conditions shown with ticks |
| ☐ | Assumptions needing validation | §5 | 10 assumptions with a field test for each |

### B2. Context engineering
| ✓ | Item | How to verify | Expected |
|---|---|---|---|
| ☐ | Retrieves product, customer, transaction info | **UI** Details → context; **Auto** `pytest tests/test_growth_core.py -k context` | Orders, cart with live price, history |
| ☐ | Retains useful memory | **Auto** `pytest -k memory` | Passes; rejection reason and outcome remembered |
| ☐ | Identifies unreliable information | **UI** Details on DEMO-1006 ("What the worker does NOT know") and DEMO-1009 | `MISSING_NAME`…; `CONTRADICTORY_DATA` |
| ☐ | Avoids unsupported recommendations | **UI** edit Priya's draft to "Flat 20% off, hurry!" → Approve edited | Red error `UNSUPPORTED_DISCOUNT_CLAIM` |

### B3. Harness engineering
| ✓ | Item | How to verify | Expected |
|---|---|---|---|
| ☐ | Tool execution | **UI** Send approved | `SENT`, provider id in Details |
| ☐ | Permissions | **Auto** `pytest -k "auth or merchant_key or dev_routes"` | 401 without key; dev routes 404 outside development |
| ☐ | Approvals | **Auto** `python -m scripts.run_scenarios unauthorised_action` | PASS 4/4 |
| ☐ | Persistent execution state | **Read** `ARCHITECTURE.md` §4; tables in Supabase | Runs, tasks, events, messages are DB rows |
| ☐ | Retries | **UI** Simulate tool outage → Send approved | `RETRYING` 1/3; after ending outage + 30s → `SENT` attempt 2 |
| ☐ | Logging | **UI** Execution log; **Read** `docs/traces/*.md` | Every step logged with actor |
| ☐ | Failure recovery | **Auto** `run_scenarios crash_and_restart` | PASS 6/6 |
| ☐ | Resumes after human intervention | **Auto** `run_scenarios pause_resume` | PASS 3/3 |
| ☐ | Resumes after restart without duplicates | Stop and start uvicorn; log line `Growth worker startup recovery`; trace `crash_and_restart.md` | "deduplicated: 1", exactly 2 messages |

### B4. Inference engineering
| ✓ | Item | How to verify | Expected |
|---|---|---|---|
| ☐ | Compare at least two AI models or approaches | **Read** `docs/eval/model_comparison.md`; re-run `python -m scripts.compare_generators --models <model1> <model2>` | Template + Gemini + Groq rows with success, guardrails, latency |
| ☐ | Quality, cost, latency, privacy explained | **Read** `EVALUATION.md` §3, `ARCHITECTURE.md` §6 | All four discussed |
| ☐ | When deterministic code beats an LLM | **Read** `ARCHITECTURE.md` §6 table | Decision-by-decision table |
| ☐ | LLM failure handled | **Auto** `run_scenarios llm_unavailable` | PASS 2/2, template fallback recorded |

### B5. Multi-model data architecture
| ✓ | Item | How to verify | Expected |
|---|---|---|---|
| ☐ | Structured records, documents, semantic info, relationships, execution history | **Read** `ARCHITECTURE.md` §7 + `docs/images/data_model.png` | One Postgres DB; vector search explained as a next step |

### B6. Agent coordination
| ✓ | Item | How to verify | Expected |
|---|---|---|---|
| ☐ | Responsibilities, shared state, human handoffs | **Read** `ARCHITECTURE.md` §8–9 | Roles table; handoff table |
| ☐ | Simpler architecture justified | §8 "why one state machine" | 3 reasons + when agents would be added |

### B7. Evaluation and improvement
| ✓ | Item | How to verify | Expected |
|---|---|---|---|
| ☐ | One successful execution | `run_scenarios happy_path` | PASS 8/8 |
| ☐ | At least two adverse scenarios | `run_scenarios` (all) | 8 adverse, all PASS |
| ☐ | Outcomes, limitations, improvements | **Read** `EVALUATION.md` §1, §5, §6 | Present |

## C. Constraints
| ✓ | Requirement | How to verify | Expected |
|---|---|---|---|
| ☐ | Only synthetic/public data | `seed_growth_demo.py`: `is_synthetic=True`, `.invalid` emails, fake phones | No real people |
| ☐ | Test payment environments only | `.env`: Razorpay keys start with `rzp_test_` | Test mode |
| ☐ | No production credentials committed | `git status` before pushing; `.env` not listed | `.env` ignored |

## D. Writing deliverables
| ✓ | Deliverable | File | How to verify | Status |
|---|---|---|---|---|
| ☐ | Entrepreneur story, 250–300 words, simple, simulated vs real marked | `docs/writing/ENTREPRENEUR_STORY.md` | Paste the body into a word counter | 286 words, evidence labelled |
| ☐ | README + workflow, reproducible | `README.md`, `docs/WORKFLOW.md` | Ask a friend to set it up from the doc alone | ✔ |
| ☐ | Technical blog, 600–800 words, includes a failed experiment, your real experience | `docs/writing/TECH_BLOG.md` | Word count (600–800) | ✔ |
| ☐ | Product description + LinkedIn post, no unsupported impact claims | `docs/writing/PRODUCT.md` | Accuracy checklist at the bottom | ✔ |
| ☐ | How you researched, verified, structured and edited | `docs/writing/WRITING_PROCESS.md` | Read the file | ✔ |

## E. What to submit
| ✓ | Item | Where | Status |
|---|---|---|---|
| ☐ | GitHub repo with working code, setup, tests | This repository | ✔ |
| ☐ | Demo video: success, human approval, failure recovery | Link in the submission email | ✔ |
| ☐ | Architecture diagram + execution traces | `docs/images/`, `docs/traces/` | ✔ |
| ☐ | Evaluation report | `docs/EVALUATION.md` | ✔ |
| ☐ | Learning note | `docs/LEARNING_NOTE.md` | ✔ |
| ☐ | Writing deliverables | `docs/writing/` | ✔ |
| ☐ | Personal contribution, collaboration, AI assistant use | `docs/CONTRIBUTION.md` | ✔ |
| ☐ | BIT Mesra writing samples | PDFs attached to the submission email; described in `CONTRIBUTION.md` | ✔ |

## F. Before any work: confirmation reply
| ✓ | Question | Status |
|---|---|---|
| ☐ | 6 months full-time, Gurugram, from Jan 2027 | Reply by email |
| ☐ | ₹15,000/month + 3-month evaluation acceptable | |
| ☐ | Field work and rural stays | |
| ☐ | Preferred joining date + submission date | |
| ☐ | Interest in writing, docs, product comms, open source | |

## Final check before sending

```powershell
cd backend
$env:PYTHONUTF8=1
python -m pytest                    # 214 passed
python -m scripts.run_scenarios     # 9 x PASS
cd ..\frontend
npm run build                       # builds with no errors
cd ..
git status                          # no .env files listed
```