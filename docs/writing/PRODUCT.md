# Product communication

The same product for two audiences. Both describe only what the prototype does
today, and neither claims business impact, because none has been measured yet.

## 1. Short product description (for a catalogue page or partner deck)

**OccasionCart Growth Worker: follow-ups that wait for your yes**

Customers often save a few items and then go quiet. Following up takes time,
and it is easy to message someone who already bought, or to quote last week's
price.

When you start it, the Growth Worker goes through your open carts. It skips
anyone who has not agreed to messages, anyone you contacted recently, and
anyone who already bought. It checks today's price and stock, then drafts a
short, polite reminder using only facts from your store. No made-up discounts,
no "hurry, only 2 left".

**Nothing is sent until you approve it.** You can send, edit or reject every
message. If a price changes or an item sells out after you approve, the
message is held back. Later, you can see which reminders were followed by a
purchase.

*Status: working prototype, tested with made-up customers and a simulated
WhatsApp channel. Not yet tried with real sellers.*

## 2. LinkedIn post

*To be published only after Eko approves any public mention.*

Small sellers don't lose customers because they don't care. They lose them
because following up is hard to keep up with.

Think of a seller who runs her shop on WhatsApp. Customers pick a few things
for a wedding, then go quiet. She means to follow up, but by night she's
tired, and she isn't sure the price she remembers is still right.

For my Eko assignment, I extended my hackathon project OccasionCart with an AI
"Growth Worker" for exactly this:

✅ Checks 11 rules before suggesting anyone: consent, recent contact, already bought, stock, price and more
✅ Drafts a short reminder using only real store facts, with no made-up discounts
✅ Waits for the seller to approve, edit or reject every message
✅ Re-checks price and stock just before sending, and holds the message if anything changed
✅ Shows afterwards which reminders were followed by a purchase

The surprise for me: getting an AI to write the message was the easy part.
The real work was making sure it never messages the wrong person, never sends
twice (even after a crash), and keeps working when the AI service is down.
I also compared two models, Gemini and an open-weight model on Groq. Both
wrote natural messages, and both hinted at new stock ("our latest
collection", "what's new") that the shop has no data for. That's why a human still approves every message.

Where it stands: a prototype, tested with made-up customers and a simulated
WhatsApp channel. I don't know yet whether it helps real sellers earn more.
Finding that out needs time with actual entrepreneurs.

Code, architecture and test scenarios:
https://github.com/Nidhi010805/OccasionCart-AI-Growth-Worker

#BuildInPublic #AIAgents #SmallBusiness #MSME #SoftwareEngineering

---

### Accuracy checklist used for both texts

| Claim | Where it is verified |
|---|---|
| "When you start it" (not automatic) | The worker runs on **Start run** / `POST /growth/runs`; no scheduler (EVALUATION.md, Limitations) |
| "11 rules" | `PRIORITY` list in `eligibility.py`; `missing_and_contradictory` trace |
| "Nothing is sent until you approve it" | `unauthorised_action` trace; `test_nothing_is_sent_without_approval` |
| "Held back if price or stock changed" | `price_changed`, `out_of_stock` traces |
| "Never sends twice, even after a crash" | `crash_and_restart` trace |
| "Keeps working when the AI service is down" | `llm_unavailable` trace |
| "Both hinted at new stock" | `docs/eval/model_comparison.md` (Gemini: "latest collection", Groq: "what's new") |
| "Shows which reminders were followed by a purchase" | `outcomes.py`; happy_path trace |
| No impact numbers | Deliberately omitted: none measured on real data |