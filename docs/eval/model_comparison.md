# Message generator comparison

Generated 2026-12-06 09:35 UTC by `python -m scripts.compare_generators` on 4 SYNTHETIC customer contexts. Re-run to refresh.

| Generator | Calls | Success | Guardrails pass | Grounded in cart | Name safe | p50 latency | Max latency | Cost | Privacy |
|---|---|---|---|---|---|---|---|---|---|
| `FALLBACK_TEMPLATE` | 4 | 100% | 100% | 100% | 100% | 0 ms | 0 ms | $0 | Local code. No data leaves the server. |
| `google_genai:gemini-3.6-flash` | 12 | 75% | 100% | 100% | 100% | 5111 ms | 10088 ms | n/a | Third-party API. Receives the minimised fact sheet only (no phone/email/ids). |
| `groq:openai/gpt-oss-20b` | 12 | 100% | 100% | 100% | 100% | 3817 ms | 8442 ms | n/a | Third-party API. Receives the minimised fact sheet only (no phone/email/ids). |

**Errors from `google_genai:gemini-3.6-flash`:** TIMEOUT after 20.0s

## Sample messages

- `FALLBACK_TEMPLATE` → DEMO-1001: "Hi Rahul! You recently picked 2 items for your wedding plans: White Polki Choker and White Potli Bag. Cart total: ₹8,690. They are still available. Would you like to complete your order?"
- `FALLBACK_TEMPLATE` → DEMO-1002: "Hi Priya! You recently picked 2 items for your festive plans: Maroon Sharara Set and Ivory Belt. Cart total: ₹8,768. They are still available. Would you like to complete your order?"
- `FALLBACK_TEMPLATE` → DEMO-1006: "Hi! You left 1 item in your cart: Silver Box Clutch. Cart total: ₹1,937. It is still available. Would you like to complete your order?"
- `FALLBACK_TEMPLATE` → DEMO-1007: "Hi Vikram! It has been a while since your last order (95 days ago). You previously shopped our outfit range. Would you like to take another look?"
- `google_genai:gemini-3.6-flash` → DEMO-1001: "Hi Rahul! We noticed you left the White Polki Choker and White Potli Bag in your cart. Your cart total is ₹8,690. Would you like to complete your order?"
- `google_genai:gemini-3.6-flash` → DEMO-1002: "Hi Priya, we noticed you left the Maroon Sharara Set and Ivory Belt in your cart. Your festive items total ₹8,768. Would you like to complete your order?"
- `google_genai:gemini-3.6-flash` → DEMO-1006: "Hi! You left the Silver Box Clutch in your cart. Your total is ₹1,937. Would you like to complete your order?"
- `google_genai:gemini-3.6-flash` → DEMO-1007: "Hi Vikram! It has been 95 days since your last purchase with us. We hope you enjoyed your past 2 orders of outfits, footwear, and accessories. Would you like to explore our latest collection today?"
- `groq:openai/gpt-oss-20b` → DEMO-1001: "Hi Rahul, you left a wedding set with a White Polki Choker and White Potli Bag worth ₹8,690. Both are still in stock at the saved price. Would you like to complete your order?"
- `groq:openai/gpt-oss-20b` → DEMO-1002: "Hi Priya, we noticed you left a festive set in your cart: Maroon Sharara Set and Ivory Belt, totaling ₹8,768. All items are still in stock at the saved price. Would you like to complete your order?"
- `groq:openai/gpt-oss-20b` → DEMO-1006: "Hi! We noticed you left a Silver Box Clutch in your cart for ₹1,937. It's still in stock at the saved price. Would you like to complete your order?"
- `groq:openai/gpt-oss-20b` → DEMO-1007: "Hi Vikram, we saw you liked outfits, footwear and accessories. You have purchased twice before and it's been 95 days since your last purchase. Would you like to see what's new?"
