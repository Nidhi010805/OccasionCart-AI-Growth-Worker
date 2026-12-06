# Learning note: "exactly once" is a lie you have to engineer around

> Draft. Replace the `[YOU: …]` parts with your own experience.

## The unfamiliar concept

**Idempotent side effects in a resumable worker.** Before this project, I
thought of "retry on failure" as a simple loop. Sending a message to a real
person is a side effect that cannot be undone, and a computer cannot know for
certain whether a call that crashed halfway actually reached the provider.
Distributed-systems writing calls this the impossibility of *exactly-once
delivery*. What you can build is *at-least-once delivery* plus
*deduplication*, which together give *effectively once*.

[YOU: where did you first read about this? Link the article/doc.]

## What I attempted

1. A retry loop with a counter: send, and if it fails, try again up to 3 times.
2. Then I listed the crash points one by one:
   * crash **before** calling the tool → safe to retry;
   * crash **after** the tool delivered but **before** we saved `SENT` →
     a naive retry sends a **second** WhatsApp message to a real customer.

## What failed

The simple loop cannot tell those two cases apart. After a restart, the
database still said "not sent", so the worker would send again. A test that
simulates "delivered, then crashed" (`test_crash_after_delivery_does_not_resend`)
makes the problem concrete.

[YOU: did you see this fail for real, or reason it out first?]

## What changed

* The task is set to `SENDING` and **committed before** the tool call, so after a
  crash we know a send *might* have happened.
* Each send gets a deterministic key, `task:<id>:send`, stored in a `UNIQUE`
  column. The tool checks it first: if a delivered message with that key exists,
  it returns "deduplicated" instead of sending.
* Even two workers racing cannot both insert. The database rejects the second,
  and that is treated as a deduplicated send.
* Startup recovery moves `SENDING` → `RETRYING` and lets the key decide.

The `crash_and_restart` scenario now shows: 2 interrupted tasks, 1
deduplicated, 1 sent, exactly 2 messages, and a second recovery that does
nothing.

## What I'd still like to understand

A real WhatsApp provider does not share my database, so the dedup check would
need the provider's own idempotency support or a reconciliation step against
its delivery records. [YOU: does the WhatsApp Business API support idempotency
keys? Look it up and note the answer here.]
