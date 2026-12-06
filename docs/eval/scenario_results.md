# Scenario results

Generated 2026-12-05 17:30 UTC by `python -m scripts.run_scenarios`.

| Scenario | Type | Result | Checks | Trace |
|---|---|---|---|---|
| Recover abandoned carts: draft, approve, edit, reject, send, measure | success | PASS | 8/8 | [happy_path](../traces/happy_path.md) |
| Product price changes after approval | adverse | PASS | 4/4 | [price_changed](../traces/price_changed.md) |
| Item sells out after approval | adverse | PASS | 3/3 | [out_of_stock](../traces/out_of_stock.md) |
| Messaging tool unavailable: retry, backoff, cap | adverse | PASS | 4/4 | [tool_outage](../traces/tool_outage.md) |
| Process crashes mid-send; restart resumes without duplicates | adverse | PASS | 6/6 | [crash_and_restart](../traces/crash_and_restart.md) |
| Merchant pauses the worker, then resumes | adverse | PASS | 3/3 | [pause_resume](../traces/pause_resume.md) |
| Unapproved send, forged status, invented discount | adverse | PASS | 4/4 | [unauthorised_action](../traces/unauthorised_action.md) |
| Missing, stale and contradictory customer data | adverse | PASS | 8/8 | [missing_and_contradictory](../traces/missing_and_contradictory.md) |
| LLM provider unavailable: fallback chain | adverse | PASS | 2/2 | [llm_unavailable](../traces/llm_unavailable.md) |
