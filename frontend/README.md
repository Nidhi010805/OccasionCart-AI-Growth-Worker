# OccasionCart AI

> **Don't search for products. Tell us where you're going.**

OccasionCart AI is an occasion-first intelligent fashion-shopping platform. A shopper describes an occasion, their budget, personal style, existing outfit, and spending priorities in natural language. OccasionCart then builds a coordinated, budget-aware cart from real merchant inventory.

It changes shopping from product-by-product searching to one complete occasion-shopping journey:

```text
Describe -> Understand -> Plan -> Curate -> Refine -> Approve -> Validate -> Pay
                                                        |
                                                   Recover if needed
```

For example:

> "My brother's wedding is at night. I already have a lavender lehenga. My budget is INR 10,000. I want premium jewellery but economical footwear and a clutch."

OccasionCart understands the context, intelligently distributes the single total budget, finds suitable catalog items, and lets the customer refine the look before checkout.

## Why OccasionCart?

People preparing for weddings, festive events, farewells, date nights, or parties are not really shopping for isolated categories. They are shopping for a complete look within a single budget. Traditional e-commerce makes them search, compare, match, and budget separately for each product.

OccasionCart helps customers:

- Shop by occasion rather than by product category
- Build coordinated looks from real, active merchant catalog products
- Allocate one total budget across the entire look
- Refine the cart conversationally, such as "make the jewellery more premium" or "find cheaper footwear"
- Approve the final cart before payment
- Recover gracefully if stock or prices change before checkout

## Customer journey

1. **Describe the occasion** - Enter the event, budget, style, existing items, and priorities in plain language.
2. **Create a look plan** - The AI identifies the shopping intent, required categories, and budget priorities, then finds coordinated products from the catalog.
3. **Review and refine** - Compare primary recommendations and alternatives, then refine the cart through conversation.
4. **Approve explicitly** - The shopper reviews and approves the exact cart; the system never purchases silently.
5. **Validate and pay** - Checkout rechecks stock, prices, cart state, and budget before initiating Razorpay Test Mode payment.
6. **Recover when conditions change** - If an item becomes unavailable or changes price, OccasionCart proposes replacements, recalculates the cart, and requires fresh approval.

## Key features

- Natural-language occasion, style, budget, and preference understanding
- Budget-aware recommendations across `OUTFIT`, `JEWELLERY`, `FOOTWEAR`, `CLUTCH`, `MAKEUP`, and `ACCESSORY`
- Complete look plans with primary recommendations, alternatives, category budgets, totals, and explanations
- Real product catalog and inventory-backed recommendations
- Versioned carts and conversational cart refinement
- Explicit customer approval before payment
- Pre-checkout validation for availability, stock, price, budget, and cart state
- Recovery workflow for unavailable or changed products
- Razorpay Test Mode checkout with server-side payment-signature verification
- Merchant dashboard for shopping sessions, orders, analytics, and audit activity

## Tech stack

| Layer | Technologies |
| --- | --- |
| Frontend | Next.js 16, React 19, TypeScript, Zustand, Axios, Lucide React |
| Styling | Tailwind CSS 4, custom CSS, and styled-jsx |
| Backend | FastAPI, Python, SQLAlchemy 2.x, Pydantic v2 |
| Data | PostgreSQL/Supabase and Alembic migrations |
| AI workflow | LangGraph, LangChain, and Gemini |
| Payments | Razorpay Test Mode |

## Application routes

| Route | Purpose |
| --- | --- |
| `/` | OccasionCart landing page |
| `/shop` | Start an AI shopping session |
| `/shop/plan` | Review the generated look plan and alternatives |
| `/shop/cart` | Review and conversationally refine the cart |
| `/shop/approval` | Explicitly approve the final cart |
| `/shop/checkout` | Validate the cart and begin payment |
| `/shop/recovery` | Resolve stock or price changes with replacements |
| `/shop/success` | Payment confirmation |
| `/merchant` | Merchant commerce overview |
| `/merchant/analytics` | Merchant analytics |
| `/merchant/audit` | Audit timeline |
| `/merchant/sessions/[sessionId]` | Shopping-session detail |

## Local setup

### Prerequisites

- Node.js 20.9 or later
- npm
- Python 3.12 or later
- PostgreSQL or a Supabase Postgres database

### 1. Start the backend

From `../backend`, create and activate a virtual environment, then install the backend dependencies:

```bash
python -m venv .venv
pip install -r requirements-dev.txt
```

Copy the backend environment template and configure the database and Razorpay test credentials:

```bash
copy .env.example .env
```

Apply migrations, seed the product catalog, and run the API:

```bash
alembic upgrade head
python -m scripts.seed_products
uvicorn app.main:app --reload
```

The API is available at `http://127.0.0.1:8000`, with docs at `http://127.0.0.1:8000/docs`.

### 2. Start the frontend

From this `frontend` directory:

```bash
npm install
```

Create `.env.local`:

```env
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000/api/v1
```

Then run:

```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

> The frontend defaults to `http://127.0.0.1:8000/api/v1` if `NEXT_PUBLIC_API_BASE_URL` is not set.

For detailed backend environment variables and commands, see [the backend README](../backend/README.md).

## Frontend scripts

```bash
npm run dev    # Start the development server
npm run build  # Create a production build
npm run start  # Run the production server
npm run lint   # Run ESLint
```

## Project structure

```text
occasioncart/
├── frontend/
│   ├── app/            # Consumer and merchant routes
│   ├── components/     # Shopping, cart, checkout, and merchant UI
│   ├── hooks/          # Agent, cart, and checkout hooks
│   ├── lib/            # API clients, types, constants, and utilities
│   └── store/          # Zustand shopping-session state
└── backend/
    ├── app/ai/         # Intent, planning, catalog, and cart workflows
    ├── app/api/        # FastAPI endpoints
    ├── app/services/   # Commerce, checkout, recovery, and analytics logic
    ├── alembic/        # Database migrations
    └── scripts/        # Product catalog seeding
```

## Trust by design

OccasionCart automates shopping effort, not customer consent. It can understand, plan, recommend, refine, validate, and recover a cart, but the customer must explicitly approve the final cart before payment starts.

This keeps the experience helpful while ensuring that recommendations never silently become transactions.
