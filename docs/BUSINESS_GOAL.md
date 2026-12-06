# Business goal and customer understanding

> **Evidence status.** No field research has been done yet. The entrepreneur
> below is a **composite persona** written for this prototype, and every
> customer in the system is synthetic. The table in section 5 lists which
> statements are assumptions that still need real evidence.

## 1. The entrepreneur (simulated persona)

**Meena** (fictional) runs a small fashion-accessories business in a
tier-2 town. She sells earrings, clutches, footwear, light makeup and a few
outfits for weddings and festivals. Most customers find her through family,
neighbours and WhatsApp status updates. She shares a digital catalogue
(OccasionCart), answers enquiries herself in the evenings, and keeps track of
"who asked about what" in her phone and in her head.

## 2. The problem

* Customers build a cart for an occasion, then go quiet. Some forget. Some
  get busy. Some bought elsewhere.
* Following up is manual, awkward and easy to forget. When she does follow
  up, she sometimes messages a customer who already bought, or quotes an old
  price.
* Past buyers drift away after a wedding season, and nobody reminds them the
  shop exists.
* She cannot tell which follow-ups actually lead to sales, so she cannot
  decide whether they are worth her time.

## 3. The Goal the worker owns

**Primary goal: `RECOVER_ABANDONED_CARTS`.** Turn more saved carts into
orders by sending one polite, accurate, merchant-approved reminder to
customers who agreed to be contacted.

**Secondary goal: `INCREASE_REPEAT_PURCHASES`.** Remind past buyers who have
been inactive for 60+ days.

The worker owns **finding, preparing, sending and measuring**. It does not
own **deciding to contact a customer**: the merchant approves every message.

## 4. Success metrics and Definition of Done

| Metric | Definition | Source |
|---|---|---|
| Conversion rate (primary) | Sent reminders followed by a qualifying purchase within 7 days ÷ sent reminders with a measured outcome (bought, opted out, or 7 days passed). For cart recovery, a qualifying purchase includes an item from the abandoned cart; for repeat purchases, any order counts | `outcomes.goal_metrics` |
| Recovered value | Value of the qualifying purchases: the cart items bought (cart recovery) or the order total (repeat purchases) | same |
| Approval rate | Approved ÷ decided drafts. Low = the worker is proposing the wrong people or wording | same |
| Edit rate | Edited ÷ approved. High = the wording is not good enough yet | same |
| Safety (must stay 0) | Sends without an approval record; duplicate sends; sends after price/stock changed | tests + `no_unauthorised_send` |
| Merchant time | Median seconds from draft to decision | same |

**Definition of Done for a run** (shown in the UI and returned by
`GET /growth/metrics`):

1. Every candidate has a decision (eligible or skipped, with reasons).
2. No task is waiting on the merchant or the messaging tool.
3. Every sent message was approved by a named merchant.
4. Every sent message has a measured outcome: the customer bought, opted
   out, or the 7-day attribution window closed.

The **target conversion rate** (`GROWTH_TARGET_CONVERSION_RATE`, default
10%) is reported separately as `target_met`. It is a placeholder to be
replaced with a baseline measured from real merchants, not a benchmark.

## 5. Assumptions that need validation

| # | Assumption | Why it matters | How to validate (field) |
|---|---|---|---|
| A1 | Abandoned carts are a meaningful share of lost sales for micro-entrepreneurs | If not, this is the wrong goal | Ask 5–10 merchants how many enquiries end without a purchase; count for one week |
| A2 | Customers are fine with one reminder; more feels like spam | Sets the cooldown (7 days) and single-message design | Ask merchants how customers react; watch opt-out rate |
| A3 | 24 hours is the right wait before a reminder | Too early is pushy, too late is useless | Compare 24h vs 72h on real carts |
| A4 | Merchants will review drafts if it takes under a minute | The whole design depends on the approval step | Time real reviews; track `median_seconds_to_merchant_decision` |
| A5 | A plain, factual message works as well as a "salesy" one | We forbid discounts and urgency because there is no data behind them | A/B with merchant-approved wording only |
| A6 | Consent is recorded somewhere reliable | Without it the worker contacts nobody (by design) | See how merchants actually collect permission today |
| A7 | WhatsApp is the right channel | The tool is a simulated WhatsApp | Ask which app customers reply to |
| A8 | Purchases after a reminder were caused by it | Current metric is last-touch with no control group | Hold out a random 20% of eligible customers and compare (see EVALUATION.md) |
| A9 | Product names in the catalogue make sense to customers in a message | Messages list item names | Show sample messages to merchants and customers in the local language |
| A10 | Low-cost phones and patchy internet are fine for the merchant UI | Eko's field reality | Test on an entry-level Android over 3G; offline queue is not built |
| A11 | Merchants prefer LLM-written messages to the template | In my comparison both LLMs wrote more natural messages but also made claims about "new" stock the store cannot back up | Show both versions to merchants; compare approval and edit rates by writer |