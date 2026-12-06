# The hard part of an AI worker isn't the AI

I built OccasionCart for a Razorpay hackathon. It's a shopping app where an AI
agent turns something like "wedding, ₹10k, something royal" into a cart from a
real catalogue. When Eko asked me to extend it into an AI worker that helps a
small seller recover abandoned carts, I thought I would spend most of my time
on prompts. I spent almost none.

## A reminder is not as simple as it sounds

On paper, a cart reminder is easy: find the carts, write "you forgot
something", send. Then I started listing what could go wrong. The customer
never agreed to get messages. Or they got one two days ago. Or they already
bought the item. The price changed, or the item sold out after the seller
approved the message. Or the server crashed halfway through sending.

Every one of these has a clear right answer, and none of them needs an AI. So
I split the work: plain code decides who gets a message, when, and whether it
is still valid. The AI, if I use it at all, only picks the words. The worker
checks eleven rules for every customer and shows all the reasons someone was
skipped, not just the first one.

## It has to be safe to stop

The worker waits for a human, so it has to be able to stop at any point and
continue later. Everything it needs is saved in PostgreSQL: runs, tasks, sent
messages, a log of every event, and what it remembers about each customer.

The tricky case is a crash right after a message is delivered but before the
worker records it. Retry blindly and the customer gets the same message twice.
So the task is marked `SENDING` and saved before the send, and every send has
a unique key in the database. After a restart, the retry hits that key and is
recorded as a duplicate instead of going out again.

While testing, two early runs crashed halfway, and the next run skipped those
customers with `ACTIVE_TASK_EXISTS`. I thought it was broken. It was right:
nobody gets a second message while one is still waiting for approval.

## The experiment that failed

Eko asked me to compare at least two AI models. I set up Gemini and an
open-weight model, GPT-OSS-20B, on Groq, ran my comparison script, and got
**0% success for both**.

The models were fine. My app reads its own settings from the `.env` file, but
the Gemini and Groq libraries look for their API keys in the system
environment, so the keys never reached them. On top of that, my first command
still had the placeholder model names in it. Once the keys loaded properly and
I used the real model names, Groq answered all 12 calls and Gemini answered 9,
with 3 timeouts.

Those timeouts showed me why the fallback matters. The worker tries the main
model, then the second one, and then a simple template. So in the real worker,
Gemini's three timeouts would have become template messages, and no customer
would have been missed.

The comparison also caught something my checks didn't. All the messages
passed my rules on discounts, urgency and prices, but for one returning
customer, both models invited them to see "our latest collection" or "what's
new". The shop has no data about new stock. It's a small thing, but it's
exactly why the seller approves every message.

## It worked on my machine, until it didn't

Everything passed on a local database, then broke twice on my laptop.
Supabase's connection pooler rejected the driver's prepared statements once
the worker repeated a query, and Windows crashed while saving reports with
"₹" and "✅" in them. Neither was a logic bug, but anyone on Windows with
Supabase would have hit both.

## What I learned

* Most of the work was not AI. It was making the worker safe: saving its
  state, avoiding duplicates, retrying, and recovering after a crash.
* Testing failures as real, runnable scenarios helped a lot. Reading their
  output is how I found small wording bugs, like "1 item… They are still
  available".
* I used Claude a lot for this assignment, and it made me much faster. My job
  was to run everything on my own setup, report what broke, check every fix,
  and make sure I could explain each decision myself.

## What I'd do next

Measure real impact by holding back some customers as a comparison group. Add
Hindi and Hinglish messages. Add a check for claims about new stock. Connect a
real WhatsApp channel. Most of all, I want to watch a real seller use this for
a week, because every number in this post comes from customers I made up.