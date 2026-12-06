# Demo video script (about 5 minutes)

Record the screen with your voice. Before recording:

```bash
cd backend
python -m scripts.seed_growth_demo --reset
uvicorn app.main:app            # terminal 1, keep visible for the restart part
cd ../frontend && npm run dev   # terminal 2
```

Open `http://localhost:3000/merchant/growth`.

| Time | Show | Say (in your own words) |
|---|---|---|
| 0:00 | README top | "OccasionCart Growth Worker: it helps a small seller recover abandoned carts. Everything you'll see uses synthetic customers and a simulated WhatsApp tool." |
| 0:20 | Goal = Recover abandoned carts, writer = Template → **Start run** | "Code decides who qualifies; the writer only drafts wording." |
| 0:40 | Metrics: 10 evaluated, 7 skipped. Scroll the table | Read 3–4 skip reasons: opted out, already bought (contradictory), price changed, cart too recent |
| 1:05 | **Details** on DEMO-1006 | "No name on file, so it says 'Hi!' and doesn't invent one. These are all the rules it checked." |
| 1:25 | Approve **Rahul** | **Human approval.** "Nothing is sent until I say yes." |
| 1:35 | On **Priya**, type "Flat 20% off today only, hurry!" → **Approve edited** → red error. Then write a polite edit → **Approve edited** | "Guardrails check my edits too. There's no discount data, so it refuses." |
| 2:00 | **Reject** DEMO-1006 with reason "will call her" | "Rejections and reasons go into memory." |
| 2:10 | Priya → **Details** → **Raise price +10%**, close | "Now the price changes *after* I approved." |
| 2:20 | **Send approved** → Rahul SENT, Priya STALE. Click again → "Nothing to do." | **Failure 1: changed price.** Show Priya's `last_error`. "And clicking twice never sends twice." |
| 2:50 | **Reset demo data** → **Start run** → approve Rahul → **Simulate tool outage** → **Send approved** → RETRYING 1/3 | **Failure 2: tool unavailable.** "It schedules a retry with backoff, and after 3 attempts it fails visibly." |
| 3:20 | **End tool outage**, wait about 30 s, **Send approved** → SENT, attempt 2. Details → one delivered message with its idempotency key | "It recovered with exactly one message." |
| 3:45 | Terminal 1: Ctrl+C uvicorn, start again, point at `Growth worker startup recovery: {...}`. Then run `python -m scripts.run_scenarios crash_and_restart` and open `docs/traces/crash_and_restart.md` | **Restart recovery.** "State lives in Postgres. A crash mid-send is recovered and the duplicate is blocked by the key. Here's the trace." |
| 4:20 | Rahul → Details → **Customer buys cart** → **Measure outcomes** → CONVERTED, Definition of Done panel | "It measures whether a purchase followed. Last-touch, no control group, so this is not proof of impact." |
| 4:45 | `docs/eval/scenario_results.md`, `docs/EVALUATION.md` | "Nine scenarios, all passing, each with a trace. Limitations and next steps are in the evaluation report." |

Tips: use 1280×800 or larger, zoom the browser to 110%, and keep the video under 6 minutes.
