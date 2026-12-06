# The hard part of an AI worker isn't the AI

> **DRAFT. Rewrite this in your own voice before publishing.** Eko asked for
> a blog that "reflects your actual experience". Every technical fact below is
> true for this repository and can be checked in the code, tests and traces.
> The `[YOU: …]` markers are places only you can fill: your own memories,
> doubts and decisions. Remove this box when done.

I started with OccasionCart, a shopping app where an AI agent turns
"wedding, ₹10k, something royal" into a cart from a real catalogue. The new
task sounded like a small extension: build a worker that helps a small seller
recover abandoned carts. I expected to spend most of my time on prompts. I
spent almost none.

## What the worker actually has to do

A cart reminder looks trivial: find carts, write "you forgot something", send.
Then you list what can go wrong. The customer never agreed to messages. They
were messaged two days ago. They already bought the item. The price changed
since they saved it. The item sold out. The phone number is missing. The
seller approved a message at 10 a.m. and the price changed at 11. The server
crashed halfway through sending.

Each of these is a question with a correct answer. None of them needs a
language model. So the first decision was the division of labour: **code
decides who, when and whether; the model, if used at all, only chooses
words.** Eligibility is eleven plain rules, and all of them are evaluated
(not just the first failure) so the seller can see every reason a customer was
skipped.

[YOU: when did this click for you? Was there a moment you wanted the LLM to
"just decide"?]

## Making it safe to stop

A worker that waits for a human has to be able to stop anywhere: after
drafting, while waiting for approval, in the middle of sending. I kept every
piece of state in PostgreSQL. Runs, tasks, sent messages, an append-only event
log, and per-customer memory are all rows. Nothing needed to resume lives in
memory.

The subtle case was the crash *between* "the provider delivered the message"
and "we recorded that it was sent". Retry naively and the customer gets two
messages. The fix has two parts: mark the task `SENDING` and commit **before**
calling the tool, and give each send an idempotency key (`task:<id>:send`)
that is `UNIQUE` in the database. On restart, `SENDING` tasks are retried, and
the tool recognises the key and records a deduplicated send instead of a
second message. The `crash_and_restart` scenario proves it: one task
delivered-but-unrecorded, one mid-send, and after recovery there are exactly
two messages.

## The experiment that failed

My first design treated message generation like any other step: if it
throws, mark the task `FAILED`. That looked reasonable until I ran the worker
with an LLM writer whose provider was unreachable (in my test environment the
API key was missing). Every eligible customer failed. One unavailable
dependency had turned the whole run into nothing. That is the opposite of
what a seller needs on a bad-network day.

The fix was a fallback chain: primary model, then secondary model, then a
deterministic template that is always labelled `FALLBACK_TEMPLATE` so a
template is never passed off as AI. Each hop is recorded (provider error,
timeout, malformed JSON, or a guardrail violation like an invented "20% off"),
so the seller can see who wrote each draft and why the others were skipped.
Now the same scenario drafts all three messages.

[YOU: how did it feel to see every task fail? What did you try first?]

## Measuring instead of claiming

The original worker could send but not learn: every follow-up's outcome
stayed `UNKNOWN`. I added attribution: a sent reminder counts as converted if
the customer buys an item from that cart within seven days. The run's
Definition of Done is concrete: every candidate decided, nothing waiting,
every send approved, every send measured.

It is also honest about its limits. This is last-touch attribution with no
control group, so it measures "bought after a reminder", not "bought because
of it". The next step is a holdout group.

## What I learned

* Most of "agent engineering" here was **harness engineering**: states,
  locks, idempotency, retries and recovery. The model is the smallest part.
* **Write the failure scenarios as runnable code**, not bullet points.
  `run_scenarios.py` produces a trace for each one, and reading those traces
  is how I noticed that the template said "1 item … They are still available".
* An AI coding assistant was useful for review. It ran the existing test suite
  and found 22 failures in older shopper tests, which I had not noticed,
  including one real bug: a missing budget was reported as `INTENT_PARSED`
  instead of `BUDGET_REQUIRED`. [YOU: describe honestly how you used it and
  what you checked yourself.]

## What I would change next

A holdout group to measure real lift; Hindi and Hinglish messages; a real
WhatsApp channel behind the same tool interface; and a lighter approval screen
for entry-level phones. Most of all, I want to watch a real seller use the
approval queue for a week, because every number in this post comes from eleven
customers I invented.
