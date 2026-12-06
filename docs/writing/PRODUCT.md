# Product communication

The same product for two audiences. Both versions stick to what the prototype
actually does today, and neither claims business impact, because none has
been measured yet.

## 1. Short product description (for a catalogue page or partner deck)

**OccasionCart Growth Worker: follow-ups that wait for your yes**

Small sellers lose sales when customers save items and go quiet. Following up
takes time, and it is easy to message the wrong person or quote an old price.

The Growth Worker checks your open carts and past customers every day. It
leaves out anyone who has not agreed to messages, anyone you contacted
recently, and anyone who already bought. It checks today's price and stock,
then drafts a short, polite reminder using only facts from your store: no
invented discounts, no "hurry, only 2 left".

**You approve, edit or reject every message.** Nothing is sent without you.
If a price changes or an item sells out after you approve, the message is held
back. Later, the worker shows you which reminders were followed by a purchase.

*Status: working prototype, tested on synthetic data with a simulated WhatsApp
channel. Not yet tried with real sellers.*

## 2. LinkedIn post

> Draft. Post only after Eko approves any public mention, and add your own
> opening line.

A small seller I imagined while building this, let's call her Meena, has a
familiar problem: customers fill a cart for a wedding, then disappear. She
means to follow up. By 10 p.m. she's too tired, and she's never sure the
price she remembers is still right.

So I extended my project OccasionCart with an AI "Growth Worker" that does the
careful part:

✅ Checks 11 rules before suggesting anyone: consent, recent contact, already bought, stock, price
✅ Drafts a short reminder using only real store facts (no made-up discounts)
✅ Waits for the seller to approve, edit or reject every message
✅ Re-checks price and stock right before sending, and holds the message if anything changed
✅ Records what happened afterwards, so the seller can see which reminders were followed by a purchase

What I learned: the AI writing the message was the easy 10%. The other 90%
was making sure it never messages the wrong person, never sends twice (even
after a crash), and keeps working when the AI service is down.

To be clear about where this stands: it's a prototype tested on synthetic
customers and a simulated WhatsApp channel. I don't know yet whether it
helps real sellers earn more. That's the next step, and it needs time with
actual entrepreneurs.

Code, architecture and test scenarios: [GitHub link]

#BuildInPublic #AIAgents #SmallBusiness #MSME #SoftwareEngineering

---

### Accuracy checklist used for both texts

| Claim | Where it is verified |
|---|---|
| "11 rules" | `eligibility.py` PRIORITY list; `missing_and_contradictory` trace |
| "Nothing is sent without you" | `unauthorised_action` trace; `test_nothing_is_sent_without_approval` |
| "Held back if price/stock changed" | `price_changed`, `out_of_stock` traces |
| "Never sends twice, even after a crash" | `crash_and_restart` trace |
| "Keeps working when the AI service is down" | `llm_unavailable` trace |
| "Shows which reminders were followed by a purchase" | `outcomes.py`; happy_path trace |
| No impact numbers | Deliberately omitted: none measured on real data |
