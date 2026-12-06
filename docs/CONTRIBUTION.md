# Personal contribution and use of AI coding assistants

## OccasionCart AI

* **Repository (this assignment):** https://github.com/Nidhi010805/OccasionCart-AI-Growth-Worker
* **Original hackathon version:** https://github.com/Nidhi010805/OccasionCart_AI
* **What it is:** A catalogue-and-checkout app for a small fashion-accessories
  seller. It has an AI shopper agent that turns occasion, budget and
  preferences into a real cart, an AI Buyer Gateway for bounded agent-to-merchant
  purchases, Razorpay Test Mode checkout, merchant analytics and an audit
  trail. For this assignment it was extended with an AI Growth Worker that
  recovers abandoned carts with merchant approval.
* **My role:** Solo project. I built OccasionCart for a Razorpay hackathon
  (Track 01, AI Growth & Agentic Commerce).
* **What I built before this assignment:** The whole application: the
  LangGraph shopper agent, catalogue and cart APIs, budget and approval checks,
  Razorpay Test Mode checkout with signature verification, the AI Buyer
  Gateway, merchant analytics, the audit trail, the Next.js frontend, and the
  first version of the Growth Worker engine. I used GitHub Copilot, ChatGPT
  and Claude while building it.
* **What I did for this assignment:**
  - Set up and ran the full system on Windows with Supabase PostgreSQL:
    214 tests and all 9 evaluation scenarios passing on my machine.
  - Hit and reported three real-environment failures: Supabase's transaction
    pooler rejecting prepared statements (`DuplicatePreparedStatement`),
    Windows cp1252 encoding crashing the trace writer, and the first model
    comparison returning 0% because API keys were not loaded. I diagnosed and
    fixed them together with the AI assistant.
  - Created the Groq and Gemini API keys, chose the models, ran the model
    comparison, read the sample messages, and decided the configuration
    (Groq open-weight model primary, Gemini secondary, template fallback).
  - Verified every UI flow by hand (approval, guardrail block, price change,
    tool outage, restart recovery) and recorded the demo video.
  - Supplied the facts, decisions and background for the writing, reviewed
    every AI draft and had it corrected wherever it did not match what really
    happened (see `docs/writing/WRITING_PROCESS.md`).
* **Hardest decision I made:** "Recommendation is not consent." The easy and
  more impressive-looking design was to let the shopper agent fill the cart
  with the products it picked. I chose to have the agent return
  recommendations and create an empty cart, so only the shopper adds items,
  and checkout requires approval of the exact cart version and amount. It
  makes the demo slightly less magical, but the AI can never spend or commit
  the customer to anything they did not choose. The Growth Worker follows the
  same principle: the AI drafts, the merchant decides.

## Industrial Knowledge Intelligence

* **Repository:** https://github.com/Asra-jml/Industrial_Knowledge_Intelligence
* **What it is:** A three-member team project built for the ET Hackathon: an AI system that ingests scattered
  industrial plant documents (P&IDs, work orders, SOPs, inspection records,
  manuals, regulations) into a knowledge graph, with a RAG copilot that answers
  with citations, maintenance and root-cause analysis agents, and compliance
  gap detection. Built with Next.js, FastAPI, Neo4j, PostgreSQL/pgvector and
  LLMs.
* **My role and contribution:** I owned two modules end to end, both
  backend and frontend:
  - **Root Cause Analysis (RCA):** given an equipment alarm (for example a
    vibration alarm on pump P-101), it retrieves that equipment's failure
    history, inspection records, work orders and corrective actions, links them
    into an investigation timeline, flags missing information and overdue
    actions, and lists *possible* contributing factors. It supports an
    engineer's investigation; it does not claim to prove the actual cause.
  - **Lessons Learned:** groups historical incidents and near-misses to find
    recurring failure patterns (repeated bearing failures, vibration incidents,
    leaks, similar failures across related equipment) and warns engineers so
    they can act preventively.
  - **Integration and agent workflows:** connected these modules' backend
    APIs to the frontend, and worked on the AI agent workflows and prompt
    orchestration behind them.
* **Collaboration:** Three members; each owned separate modules (the others
  built the knowledge graph, the RAG copilot and compliance features) and we
  integrated them in one shared GitHub repository.
* **Stack:** Python and FastAPI backend, a Neo4j knowledge graph, FAISS with
  sentence-transformers for retrieval, pdfplumber and Tesseract OCR for
  document ingestion, LLM calls through an OpenAI-compatible client, and a
  Next.js frontend.

## How I used AI coding assistants

| Tool | Used for | What I checked or did myself |
|---|---|---|
| Claude (Anthropic) | Reviewed the repo against Eko's assignment. Wrote most of the new code for this assignment: growth API routes and startup recovery, outcome measurement and Definition of Done, LLM writers with a fallback chain, synthetic simulation controls, the scenario runner and model comparison scripts, the merchant Growth Worker page, and the outcome migration. Updated 22 out-of-date tests (and found one real bug: a missing budget was reported as `INTENT_PARSED`), fixed frontend build type errors, and drafted all documentation and writing. | Ran every test and scenario on my own setup; reported each failure and checked the fixes; ran the real LLM comparison and chose the models; verified the UI flows by hand; recorded the demo; reviewed and corrected every writing draft; studied worker.py, approval.py and outcomes.py so I can explain every design decision myself |
| GitHub Copilot | Code completion while building OccasionCart and my IKI features | Reviewed suggestions before accepting them |
| ChatGPT | Explaining concepts, debugging errors and drafting code during OccasionCart and IKI | Tested and adapted the code myself |

**Principles I followed:**

* I treated AI as a fast collaborator, not as the owner of the work: every
  change was run, tested and checked on my own machine before I accepted it.
* I do not submit code I cannot explain. Where the AI wrote code, I went
  through it until I understood why it works.
* Every claim in the docs is backed by a test, trace or command output.
  Business impact is not claimed, because it was not measured.

## Writing samples (BIT Mesra News and Publication Society)

I was a Full Stack & AI Developer at the News and Publication Society (NAPS),
BIT Mesra, from November 2023 to March 2026, and also wrote for its
publications. Two of my published articles, in Hindi, are attached to the
submission email as PDFs:

1. **प्रेम मंदिर (Prem Mandir)**, Art and Culture: a feature on the Prem
   Mandir in Vrindavan, covering its history and construction, its
   architecture, and what it says about selfless love.
2. **सिनेमा में समाज का प्रतिबिंब: फिल्म और सामाजिक परिवर्तन (Cinema as a
   mirror of society: film and social change)**: an essay on how Indian films
   have both reflected and shaped social attitudes, from harmful stereotypes
   to films that raised awareness of mental health, equality and the
   environment.