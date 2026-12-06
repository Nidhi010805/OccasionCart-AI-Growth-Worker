# How the writing was researched, verified, structured and edited

> **Fill this in truthfully before submitting.** Eko explicitly allows AI help
> but asks you to explain it. Below is what is already true about how these
> drafts were produced. Add what *you* did.

## Use of AI tools

* An AI assistant (Claude) produced **first drafts** of the entrepreneur
  story, technical blog, product description, LinkedIn post, learning note
  and the technical docs. It wrote them from the code, test results and
  generated traces in this repository.
* [YOU: which drafts did you rewrite, and how much? What did you cut or
  change because it did not sound like you or was not accurate?]

## Research

* **Product facts** come from the code and from the `run_scenarios` traces.
  No feature is described that is not in the repository.
* **The entrepreneur** is a composite persona, labelled as such. No interviews
  have been done yet.
* [YOU: anything you read about micro-entrepreneurs, WhatsApp commerce, or
  Eko's distribution model, with sources.]

## Verification

* Every claim in the product description and LinkedIn post maps to a test or
  trace (checklist at the bottom of [PRODUCT.md](PRODUCT.md)).
* Numbers in the story and blog (11 customers, 7 skipped, 3 drafted, 22 older
  tests failing, 213 tests passing) were checked against command output.
* Business-impact claims were removed because nothing has been measured with
  real users.
* [YOU: did someone else read it? What did they catch?]

## Structure

* **Story (non-technical reader):** a person and a problem first, the product
  in plain words second, evidence status at the end. No jargon.
* **Blog (engineers and students):** one main idea ("the hard part isn't the
  AI"), the failure that changed the design, then lessons.
* **Product copy (sellers/partners):** problem, what it does, what it does
  not do, current status.
* **Same facts, different words:** "idempotency key" in the blog becomes
  "never sends twice, even after a crash" in the LinkedIn post.

## Editing

* Plain English, short sentences. Avoided "revolutionise", "seamless",
  "game-changing".
* [YOU: your own editing passes, e.g. reading aloud, cutting to word limits.]
