# How the writing was researched, verified, structured and edited

## How I used AI

I used Claude (Anthropic) for this assignment, including the writing. It
wrote the first drafts of the entrepreneur story, the blog, the product
description, the LinkedIn post, the learning note and the technical docs,
based on the code, my test results and the traces in this repository.

My part in the writing:

* **The facts came from my own runs.** The blog and the learning note are
  about things that actually happened when I ran the project on my laptop: the
  Supabase pooler error, the Windows encoding crash, the first model
  comparison that gave 0%, Gemini's timeouts, Groq's rate limits, and the
  `ACTIVE_TASK_EXISTS` skips that confused me after two runs crashed. I
  reported each of these as it happened.
* **The decisions are mine.** For example, choosing Groq as the main model,
  Gemini as the backup and the template as the final fallback, and keeping
  the seller's approval on every message.
* **My background.** My project roles, the IKI team details and my NAPS
  articles came from me.
* **I reviewed every draft** and asked for changes wherever something was
  wrong or did not sound right. The first versions of the story and the blog
  read too much like a report, so I had them rewritten in a simpler, more
  personal voice. I also asked for the story's "[Assumption]" and
  "[Simulated]" tags to go. It now makes the difference between real and
  made-up clear through the wording instead ("I made her up", "my guess is",
  "in my test with made-up carts").

## Research

* **Product facts** come from the code and from my own `run_scenarios` and
  `compare_generators` output. The texts describe only what the repository
  actually does.
* **Meena** is a made-up seller, and the story says so in its first line. I
  have not interviewed a real seller yet.
* **Eko's context** comes from the assignment email: micro-entrepreneurs,
  low-cost phones, patchy internet and local languages.

## Checking the facts

* Every claim in the product description and LinkedIn post is linked to a
  test, a trace or a result file (see the table at the end of
  [PRODUCT.md](PRODUCT.md)).
* I checked the numbers against output from my own machine: 214 tests passing,
  9 of 9 scenarios passing, 10 carts checked, 3 messages drafted and 7
  skipped, Groq 12 of 12 and Gemini 9 of 12.
* Reviewing the drafts caught several mistakes, which were corrected:
  - The story said the worker runs "every evening"; it only runs when the
    seller starts it.
  - The story said "eleven customers" while describing ten carts.
  - The product description said it checks carts "every day"; same problem.
  - The evaluation listed the wrong recovered value (₹1,949 instead of the
    ₹8,690 from my own run) and the wrong reason for the LLM failure in my
    trace.
  - The architecture doc said edit rates were tracked "per writer"; the code
    only tracks them per run.
* No business impact is claimed anywhere, because none has been measured with
  real users.

## Structure

* **Story (for someone who knows nothing about AI):** a person and her
  problem first, then what the worker does in plain words, then honestly what
  is still unknown.
* **Blog (for engineers and students):** one main idea (the hard part isn't
  the AI), the experiment that failed, then what I learned.
* **Product copy (for sellers and partners):** the problem, what it does,
  what it does not do, and where it stands today.
* **The same facts in different words:** "a unique key in the database" in
  the blog becomes "never sends twice, even after a crash" in the LinkedIn
  post.

## Editing

* Simple English and short sentences, with no hype words like
  "revolutionary" or "seamless".
* Word limits checked: the story is 298 words (limit 250–300) and the blog is
  791 words (limit 600–800).