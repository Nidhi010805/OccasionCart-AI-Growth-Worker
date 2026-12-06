"use client";

import Link from "next/link";
import { useState, type ReactNode } from "react";
import {
  ArrowRight,
  Check,
  ChevronDown,
  ShieldCheck,
  Sparkles,
  WalletCards,
  Wallet,
  X,
} from "lucide-react";

/* =========================================
   CONTENT
   Kept close to the page so copy stays easy
   to scan and edit without hunting through JSX.
========================================= */

const OCCASIONS = [
  "Brother's wedding",
  "College farewell",
  "Diwali party",
  "Date night",
];

const JOURNEY_STEPS = [
  {
    number: "01",
    title: "Describe your occasion",
    text: "Tell us the event, your budget, and anything you're already wearing.",
  },
  {
    number: "02",
    title: "Get a curated look",
    text: "We put together a coordinated outfit from real, in-stock products.",
  },
  {
    number: "03",
    title: "Refine your choices",
    text: "Want premium jewellery but cheaper footwear? Just ask.",
  },
  {
    number: "04",
    title: "Review & approve",
    text: "Nothing moves to checkout until you've looked it over.",
  },
];

const INSPIRATION = [
  {
    image:
      "https://images.unsplash.com/photo-1610030469983-98e550d6193c?auto=format&fit=crop&w=900&q=85",
    tag: "Wedding night",
    title: "Royal & refined",
    alt: "Bride in an embellished red and gold lehenga for a wedding function",
    size: "large",
  },
  {
    image:
      "https://images.unsplash.com/photo-1529139574466-a303027c1d8b?auto=format&fit=crop&w=700&q=85",
    tag: "Date night",
    title: "Modern minimal",
    alt: "Woman in a sleek modern outfit for an evening out",
    size: "small",
  },
  {
    image:
      "https://images.unsplash.com/photo-1595777457583-95e059d581b8?auto=format&fit=crop&w=700&q=85",
    tag: "Diwali",
    title: "Festive details",
    alt: "Festive traditional outfit with statement jewellery for Diwali",
    size: "small",
  },
];

const COMPARISON = {
  before: [
    "Search category by category",
    "Juggle a dozen open tabs",
    "Match colours and pieces by eye",
    "Track spending in your head",
  ],
  after: [
    "Start with your occasion, not a search bar",
    "One coordinated look, in one place",
    "Pieces matched for you, refined on request",
    "Budget stays visible the whole time",
  ],
};

const TRUST_POINTS = [
  {
    title: "Real catalog products",
    text: "Every recommendation is an active, in-stock item from our merchant catalog — not a mock-up.",
  },
  {
    title: "Your budget, always visible",
    text: "You set one total. We show you exactly how it's allocated as you refine the look.",
  },
  {
    title: "Nothing ships without you",
    text: "Payment only happens after you've reviewed and approved the final cart.",
  },
];

const FAQS = [
  {
    q: "How does OccasionCart build my look?",
    a: "You describe the occasion, your budget, and anything you already own. We match that against real catalog products and put together a coordinated outfit across categories like jewellery, footwear and accessories.",
  },
  {
    q: "Can I tell OccasionCart what I already own?",
    a: "Yes. Mention it in your description — for example, a lehenga or saree you already have — and the rest of the look is built around it.",
  },
  {
    q: "Can I change the recommendations?",
    a: "Yes. Ask for more premium jewellery, cheaper footwear, a different colour, or anything else, and the cart updates to match.",
  },
  {
    q: "Will it stay within my budget?",
    a: "Your total budget is set upfront and stays visible throughout. You decide which categories should get more or less of it.",
  },
  {
    q: "Do I review the cart before payment?",
    a: "Always. You see the final products and total amount and give explicit approval before moving to checkout.",
  },
];

export default function HomePage() {
  return (
    <main className="home-page">
      <HeroSection />
      <ValueStrip />
      <HowItWorks />
      <InspirationSection />
      <ComparisonSection />
      <PersonalizationSection />
      <TrustSection />
      <FaqSection />
      <FinalCtaSection />
      <HomeStyles />
    </main>
  );
}

/* =========================================
   HERO
========================================= */

function HeroSection() {
  return (
    <section className="home-hero">
      <div className="oc-container home-hero-grid">
        <div className="home-hero-copy">
          <h1>
            Don&apos;t search for products.
            <span> Tell us where you&apos;re going.</span>
          </h1>

          <p className="home-hero-description">
            Describe the occasion, your budget and what you already own.
            We&apos;ll put together a coordinated look from real, in-stock
            products — and you approve everything before it reaches
            checkout.
          </p>

          <div className="home-hero-actions">
            <Link href="/shop" className="home-btn home-btn-primary">
              Build My Look <Sparkles size={15} aria-hidden="true" />
            </Link>
            <a href="#how-it-works" className="home-btn home-btn-secondary">
              See How It Works
            </a>
          </div>

          <p className="home-social-proof">
            Built for effortless occasion shopping
          </p>

          <div className="home-occasion-area">
            <span className="home-eyebrow">Try an occasion</span>
            <div className="home-occasion-list">
              {OCCASIONS.map((occasion) => (
                <Link key={occasion} href="/shop" className="home-occasion-chip">
                  {occasion}
                </Link>
              ))}
            </div>
          </div>
        </div>

        <div className="home-preview-wrap">
          <HeroCartPreview />
        </div>
      </div>
    </section>
  );
}

function HeroCartPreview() {
  return (
    <div className="home-cart-card" aria-label="Example curated look">
      <span className="home-cart-example-label">Example curated look</span>

      <div className="home-cart-prompt">
        <div className="home-cart-prompt-icon">
          <Sparkles size={13} aria-hidden="true" />
        </div>
        <p>
          &ldquo;Brother&apos;s wedding, night function. I already have a
          lavender lehenga. Budget ₹10,000.&rdquo;
        </p>
      </div>

      <div className="home-cart-heading">
        <h3>Curated cart</h3>
        <div className="home-cart-budget">
          <span>Total budget</span>
          <strong>₹9,196 / ₹10,000</strong>
        </div>
      </div>

      <ul className="home-cart-products">
        <PreviewItem
          image="https://images.unsplash.com/photo-1599643478518-a784e5dc4c8f?auto=format&fit=crop&w=180&q=85"
          category="Jewellery"
          name="Kundan Choker Set"
          meta="Silver / lavender accents"
          price="₹3,450"
        />
        <PreviewItem
          image="https://images.unsplash.com/photo-1543163521-1bf539c55dd2?auto=format&fit=crop&w=180&q=85"
          category="Footwear"
          name="Embellished Block Heels"
          meta="Silver / 3 inch"
          price="₹2,899"
        />
        <PreviewItem
          image="https://images.unsplash.com/photo-1584917865442-de89df76afd3?auto=format&fit=crop&w=180&q=85"
          category="Clutch"
          name="Pearl Trim Potli"
          meta="Metallic silver"
          price="₹1,549"
        />
      </ul>

      <div className="home-add-makeup">
        <Wallet size={16} aria-hidden="true" />
        <div>
          <strong>₹804 remaining</strong>
          <small>Room for one more category, like makeup</small>
        </div>
      </div>
    </div>
  );
}

function PreviewItem({
  image,
  category,
  name,
  meta,
  price,
}: {
  image: string;
  category: string;
  name: string;
  meta: string;
  price: string;
}) {
  return (
    <li className="home-preview-item">
      <div className="home-preview-image">
        <img src={image} alt="" loading="lazy" />
      </div>

      <div className="home-preview-info">
        <span>{category}</span>
        <strong>{name}</strong>
        <small>{meta}</small>
      </div>

      <strong className="home-preview-price">{price}</strong>
    </li>
  );
}

/* =========================================
   VALUE STRIP
========================================= */

function ValueStrip() {
  return (
    <section className="home-value-strip" aria-label="Why OccasionCart, in brief">
      <div className="oc-container home-value-grid">
        <Feature
          icon={<Sparkles size={18} aria-hidden="true" />}
          title="Built around your occasion"
          text="Shop by event, not by endless category pages."
        />
        <Feature
          icon={<WalletCards size={18} aria-hidden="true" />}
          title="Your budget, your priorities"
          text="Tell us where to spend more and where to save."
        />
        <Feature
          icon={<ShieldCheck size={18} aria-hidden="true" />}
          title="You have the final say"
          text="Refine freely — nothing is bought without your approval."
        />
      </div>
    </section>
  );
}

function Feature({ icon, title, text }: { icon: ReactNode; title: string; text: string }) {
  return (
    <article className="home-feature">
      <div className="home-feature-icon">{icon}</div>
      <div>
        <strong>{title}</strong>
        <p>{text}</p>
      </div>
    </article>
  );
}

/* =========================================
   HOW IT WORKS — connected journey
========================================= */

function HowItWorks() {
  return (
    <section id="how-it-works" className="home-how">
      <div className="oc-container">
        <div className="home-section-heading">
          <span className="home-eyebrow">How it works</span>
          <h2>
            From one description
            <br />
            to a complete look.
          </h2>
          <p>
            Four steps take you from a occasion in mind to a coordinated,
            budget-checked cart ready for checkout.
          </p>
        </div>

        <ol className="home-journey-track">
          {JOURNEY_STEPS.map((step, i) => (
            <li className="home-journey-card" key={step.number}>
              <div className="home-journey-number" aria-hidden="true">
                {step.number}
              </div>
              <h3>{step.title}</h3>
              <p>{step.text}</p>
              {i < JOURNEY_STEPS.length - 1 && (
                <span className="home-journey-arrow" aria-hidden="true">
                  <ArrowRight size={16} />
                </span>
              )}
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

/* =========================================
   INSPIRATION
========================================= */

function InspirationSection() {
  return (
    <section className="home-inspiration">
      <div className="oc-container home-inspiration-grid">
        <div className="home-inspiration-copy">
          <span className="home-eyebrow">Curated for real plans</span>
          <h2>Looks that feel considered, not random.</h2>
          <p>
            From weddings to date nights, every look balances your outfit,
            budget and priorities into one coordinated direction.
          </p>
          <Link href="/shop" className="home-inline-link">
            Explore a look <ArrowRight size={15} aria-hidden="true" />
          </Link>
        </div>

        <div className="home-look-grid">
          {INSPIRATION.map((look) => (
            <figure
              key={look.title}
              className={`home-look-card ${look.size === "large" ? "home-look-large" : ""}`}
            >
              <img src={look.image} alt={look.alt} loading="lazy" />
              <figcaption>
                <span>{look.tag}</span>
                <strong>{look.title}</strong>
              </figcaption>
            </figure>
          ))}
        </div>
      </div>
    </section>
  );
}

/* =========================================
   WHY OCCASIONCART — comparison
========================================= */

function ComparisonSection() {
  return (
    <section className="home-comparison" aria-labelledby="why-occasioncart">
      <div className="oc-container">
        <div className="home-section-heading">
          <span className="home-eyebrow">Why OccasionCart</span>
          <h2 id="why-occasioncart">A different way to get ready.</h2>
        </div>

        <div className="home-comparison-grid">
          <div className="home-comparison-col home-comparison-before">
            <span className="home-comparison-label">Traditional shopping</span>
            <ul>
              {COMPARISON.before.map((line) => (
                <li key={line}>
                  <X size={14} aria-hidden="true" />
                  <span>{line}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="home-comparison-col home-comparison-after">
            <span className="home-comparison-label">OccasionCart</span>
            <ul>
              {COMPARISON.after.map((line) => (
                <li key={line}>
                  <Check size={14} aria-hidden="true" />
                  <span>{line}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </section>
  );
}

/* =========================================
   PERSONALIZATION EXAMPLE
========================================= */

function PersonalizationSection() {
  return (
    <section className="home-experience">
      <div className="oc-container home-experience-grid">
        <div className="home-experience-copy">
          <span className="home-eyebrow">Shop differently</span>
          <h2>
            Stop searching.
            <br />
            Start describing.
          </h2>
          <p>
            Traditional shopping makes you search category by category.
            OccasionCart starts with the thing that actually matters — where
            you&apos;re going.
          </p>

          <div className="home-check-list">
            <CheckRow>Tell us what you already own</CheckRow>
            <CheckRow>Set one total shopping budget</CheckRow>
            <CheckRow>Choose where to spend more or less</CheckRow>
            <CheckRow>Refine the cart in your own words</CheckRow>
          </div>

          <Link href="/shop" className="home-inline-link">
            Try OccasionCart <ArrowRight size={15} aria-hidden="true" />
          </Link>
        </div>

        <div className="home-conversation-card">
          <div className="home-conversation-top">
            <span>
              <span className="home-status-dot" aria-hidden="true" />
              OccasionCart
            </span>
            <span>Online</span>
          </div>

          <p className="home-user-message">
            Bhai ki shaadi hai, night function. Lavender lehenga already hai.
            Budget ₹10k. Jewellery premium chahiye but footwear aur clutch
            economical.
          </p>

          <div className="home-ai-message">
            <div className="home-ai-avatar">
              <Sparkles size={14} aria-hidden="true" />
            </div>
            <div>
              <strong>Got it.</strong>
              <p>
                Building a royal, elegant wedding look around your lavender
                lehenga — premium jewellery, and the rest kept economical.
              </p>
            </div>
          </div>

          <div className="home-plan-mini">
            <MiniPlan label="Jewellery" value="Premium" />
            <MiniPlan label="Footwear" value="Economical" />
            <MiniPlan label="Clutch" value="Economical" />
          </div>
        </div>
      </div>
    </section>
  );
}

function CheckRow({ children }: { children: ReactNode }) {
  return (
    <div className="home-check-row">
      <span>
        <Check size={12} aria-hidden="true" />
      </span>
      {children}
    </div>
  );
}

function MiniPlan({ label, value }: { label: string; value: string }) {
  return (
    <div className="home-plan-mini-item">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

/* =========================================
   TRUST & CONTROL
========================================= */

function TrustSection() {
  return (
    <section className="home-trust">
      <div className="oc-container">
        <div className="home-section-heading">
          <span className="home-eyebrow">Trust &amp; control</span>
          <h2>Your style. Your budget. Your final say.</h2>
        </div>

        <div className="home-trust-grid">
          {TRUST_POINTS.map((point) => (
            <article className="home-trust-card" key={point.title}>
              <ShieldCheck size={20} aria-hidden="true" />
              <strong>{point.title}</strong>
              <p>{point.text}</p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}

/* =========================================
   FAQ
========================================= */

function FaqSection() {
  const [openIndex, setOpenIndex] = useState<number | null>(0);

  return (
    <section className="home-faq" aria-labelledby="faq-heading">
      <div className="oc-container home-faq-inner">
        <div className="home-section-heading">
          <span className="home-eyebrow">FAQ</span>
          <h2 id="faq-heading">Good to know.</h2>
        </div>

        <div className="home-faq-list">
          {FAQS.map((item, index) => {
            const isOpen = openIndex === index;
            const panelId = `faq-panel-${index}`;
            const buttonId = `faq-button-${index}`;

            return (
              <div className="home-faq-item" key={item.q}>
                <h3 className="home-faq-question">
                  <button
                    type="button"
                    id={buttonId}
                    aria-expanded={isOpen}
                    aria-controls={panelId}
                    onClick={() => setOpenIndex(isOpen ? null : index)}
                  >
                    {item.q}
                    <ChevronDown
                      size={16}
                      aria-hidden="true"
                      className="home-faq-chevron"
                    />
                  </button>
                </h3>
                <div
                  id={panelId}
                  role="region"
                  aria-labelledby={buttonId}
                  className="home-faq-answer"
                  hidden={!isOpen}
                >
                  <p>{item.a}</p>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}

/* =========================================
   FINAL CTA
========================================= */

function FinalCtaSection() {
  return (
    <section className="home-final-section">
      <div className="oc-container">
        <div className="home-final-cta">
          <div className="home-final-glow" aria-hidden="true" />

          <div className="home-final-copy">
            <span className="home-eyebrow home-eyebrow-light">
              Your next look starts here
            </span>
            <h2>Ready for your perfect look?</h2>
            <p>
              Skip the endless tabs. Tell OccasionCart what you&apos;re
              getting ready for and see a first draft in moments.
            </p>
          </div>

          <Link href="/shop" className="home-btn home-btn-light">
            Start Shopping <ArrowRight size={15} aria-hidden="true" />
          </Link>
        </div>

        <p className="home-merchant-note">
          For merchants — understand shopping sessions and customer demand on{" "}
          <Link href="/merchants">the merchant dashboard</Link>.
        </p>
      </div>
    </section>
  );
}

/* =========================================
   STYLES
   Single source of truth — no override layers.
========================================= */

function HomeStyles() {
  return (
    <style jsx global>{`
      /* ---------- Local tokens (additive — does not touch existing
         global --brand / --brand-soft / --muted / --gold / --success) ---------- */
      .home-page {
        --ink: #241416;
        --ink-soft: #5c4a4e;
        --line: #e7dad7;
        --line-soft: #f1e6e3;
        --surface: #fffdfb;
        --radius-sm: 10px;
        --radius-md: 16px;
        --radius-lg: 22px;
        --ease: cubic-bezier(0.22, 0.61, 0.36, 1);
        --gap-section: clamp(64px, 8vw, 104px);

        background: #fbf8f6;
        color: var(--ink);
        overflow-x: hidden;
      }

      .home-page * {
        box-sizing: border-box;
      }

      .home-page :focus-visible {
        outline: 2px solid var(--brand, #68172f);
        outline-offset: 3px;
        border-radius: 4px;
      }

      /* ---------- Type scale ---------- */
      /* Display  h1        clamp(40px, 5vw, 60px) / 1.04 */
      /* Section  h2        clamp(30px, 3.4vw, 44px) / 1.1 */
      /* Card     h3        18px / 1.3 */
      /* Body                15px / 1.7 */
      /* Small supporting    13px / 1.6 */
      /* Eyebrow / label     11px, 700, 0.1em tracking */
      /* Button              13px, 700 */

      .home-page h1,
      .home-page h2,
      .home-page h3 {
        font-family: Georgia, "Times New Roman", serif;
        color: var(--ink);
        margin: 0;
      }

      .home-page p {
        margin: 0;
        color: var(--ink-soft);
      }

      .home-eyebrow {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        color: var(--brand, #68172f);
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.1em;
        text-transform: uppercase;
      }

      .home-eyebrow-light {
        color: rgba(255, 255, 255, 0.75);
      }

      /* ---------- Buttons ---------- */
      .home-btn {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: 8px;
        min-height: 48px;
        padding: 0 22px;
        border-radius: var(--radius-sm);
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        font-size: 13px;
        font-weight: 700;
        text-decoration: none;
        border: 1px solid transparent;
        transition: transform 200ms var(--ease), box-shadow 200ms var(--ease),
          background 200ms var(--ease);
      }

      .home-btn-primary {
        background: var(--brand, #68172f);
        color: #fff;
        box-shadow: 0 10px 24px rgba(104, 23, 47, 0.22);
      }

      .home-btn-primary:hover {
        transform: translateY(-2px);
        box-shadow: 0 14px 30px rgba(104, 23, 47, 0.28);
      }

      .home-btn-secondary {
        border-color: #d8c8c5;
        background: rgba(255, 255, 255, 0.6);
        color: var(--ink);
      }

      .home-btn-secondary:hover {
        border-color: var(--brand, #68172f);
        color: var(--brand, #68172f);
      }

      .home-btn-light {
        background: #fff;
        color: #58142a;
        flex-shrink: 0;
      }

      .home-btn-light:hover {
        transform: translateY(-2px);
      }

      /* ---------- Layout shell ---------- */
      .oc-container {
        max-width: 1180px;
        margin: 0 auto;
        padding: 0 24px;
      }

      .home-page > section {
        padding-block: var(--gap-section);
      }

      .home-page > section + section {
        border-top: 1px solid var(--line-soft);
      }

      .home-section-heading {
        max-width: 620px;
        margin: 0 auto 44px;
        text-align: center;
      }

      .home-section-heading h2 {
        margin-top: 12px;
        font-size: clamp(30px, 3.4vw, 44px);
        line-height: 1.1;
        letter-spacing: -0.02em;
        font-weight: 500;
      }

      .home-section-heading p {
        margin-top: 14px;
        font-size: 15px;
        line-height: 1.7;
      }

      .home-inline-link {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        margin-top: 26px;
        color: var(--brand, #68172f);
        text-decoration: none;
        font-size: 13px;
        font-weight: 700;
      }

      .home-inline-link svg {
        transition: transform 200ms var(--ease);
      }

      .home-inline-link:hover svg {
        transform: translateX(3px);
      }

      /* ==================================
         HERO
      ================================== */
      .home-hero {
        padding-top: clamp(56px, 7vw, 88px);
        padding-bottom: clamp(56px, 7vw, 80px);
      }

      .home-hero-grid {
        display: grid;
        grid-template-columns: minmax(0, 1.1fr) minmax(340px, 0.9fr);
        gap: 72px;
        align-items: center;
      }

      .home-hero-copy {
        max-width: 620px;
        animation: home-rise 700ms var(--ease) both;
      }

      .home-hero h1 {
        font-size: clamp(42px, 4.6vw, 60px);
        line-height: 1.04;
        letter-spacing: -0.03em;
        font-weight: 700;
      }

      .home-hero h1 span {
        color: var(--brand, #68172f);
      }

      .home-hero-description {
        max-width: 540px;
        margin-top: 22px;
        font-size: 16px;
        line-height: 1.7;
      }

      .home-hero-actions {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 14px;
        margin-top: 30px;
      }

      .home-social-proof {
        margin-top: 22px;
        color: #8a7a7e;
        font-size: 13px;
      }

      .home-occasion-area {
        margin-top: 30px;
        padding-top: 22px;
        border-top: 1px solid var(--line-soft);
      }

      .home-occasion-list {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        margin-top: 10px;
      }

      .home-occasion-chip {
        padding: 8px 14px;
        border: 1px solid #e2d8d5;
        border-radius: 999px;
        background: #fffdfc;
        color: var(--ink-soft);
        text-decoration: none;
        font-size: 12px;
        font-weight: 600;
        transition: border-color 180ms var(--ease), background 180ms var(--ease),
          color 180ms var(--ease), transform 180ms var(--ease);
      }

      .home-occasion-chip:hover {
        border-color: var(--brand, #68172f);
        background: var(--brand-soft, #f7e9ec);
        color: var(--brand, #68172f);
        transform: translateY(-1px);
      }

      /* ---------- Hero cart preview ---------- */
      .home-preview-wrap {
        width: 100%;
        max-width: 420px;
        justify-self: end;
        animation: home-rise 700ms var(--ease) 120ms both;
      }

      .home-cart-card {
        position: relative;
        padding: 22px;
        border: 1px solid var(--line);
        border-radius: var(--radius-lg);
        background: var(--surface);
        box-shadow: 0 24px 60px rgba(69, 40, 48, 0.1);
      }

      .home-cart-example-label {
        display: inline-block;
        margin-bottom: 14px;
        padding: 4px 10px;
        border-radius: 999px;
        background: var(--brand-soft, #f7e9ec);
        color: var(--brand, #68172f);
        font-size: 10px;
        font-weight: 800;
        letter-spacing: 0.08em;
        text-transform: uppercase;
      }

      .home-cart-prompt {
        display: flex;
        gap: 10px;
        align-items: flex-start;
        padding: 13px 14px;
        border-radius: var(--radius-sm);
        background: #faf5f3;
      }

      .home-cart-prompt-icon {
        width: 26px;
        height: 26px;
        flex-shrink: 0;
        display: grid;
        place-items: center;
        border-radius: 999px;
        background: var(--brand, #68172f);
        color: #fff;
      }

      .home-cart-prompt p {
        margin: 0;
        color: #5e4c50;
        font-family: Georgia, serif;
        font-size: 13px;
        font-style: italic;
        line-height: 1.55;
      }

      .home-cart-heading {
        display: flex;
        justify-content: space-between;
        align-items: flex-end;
        gap: 16px;
        padding: 18px 2px 12px;
        border-bottom: 2px solid var(--brand, #68172f);
      }

      .home-cart-heading h3 {
        font-size: 20px;
        font-weight: 700;
      }

      .home-cart-budget {
        text-align: right;
      }

      .home-cart-budget span {
        display: block;
        color: #9b8188;
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
      }

      .home-cart-budget strong {
        display: block;
        margin-top: 3px;
        color: var(--ink);
        font-size: 13px;
      }

      .home-cart-products {
        list-style: none;
        margin: 0;
        padding: 0;
      }

      .home-preview-item {
        display: grid;
        grid-template-columns: 58px minmax(0, 1fr) auto;
        gap: 12px;
        align-items: center;
        padding: 13px 0;
        border-bottom: 1px solid var(--line-soft);
      }

      .home-preview-item:last-child {
        border-bottom: 0;
      }

      .home-preview-image {
        width: 58px;
        height: 64px;
        overflow: hidden;
        border-radius: 10px;
        background: #f2ecea;
      }

      .home-preview-image img {
        width: 100%;
        height: 100%;
        display: block;
        object-fit: cover;
      }

      .home-preview-info {
        min-width: 0;
        display: grid;
        gap: 2px;
      }

      .home-preview-info span {
        color: var(--brand, #68172f);
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 0.05em;
        text-transform: uppercase;
      }

      .home-preview-info strong {
        overflow: hidden;
        color: var(--ink);
        font-size: 13px;
        text-overflow: ellipsis;
        white-space: nowrap;
      }

      .home-preview-info small {
        color: #9a858a;
        font-size: 11px;
      }

      .home-preview-price {
        color: var(--ink);
        font-size: 13px;
      }

      .home-add-makeup {
        display: flex;
        align-items: center;
        gap: 12px;
        margin-top: 10px;
        padding-top: 14px;
        border-top: 1px dashed var(--line);
        color: var(--brand, #68172f);
      }

      .home-add-makeup div {
        display: grid;
        gap: 1px;
      }

      .home-add-makeup strong {
        color: var(--ink);
        font-size: 13px;
      }

      .home-add-makeup small {
        color: #9a8b8f;
        font-size: 11px;
      }

      /* ==================================
         VALUE STRIP
      ================================== */
      .home-value-strip {
        background: rgba(255, 250, 247, 0.7);
        border-top: 1px solid var(--line-soft);
        padding-block: 0 !important;
      }

      .home-value-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
      }

      .home-feature {
        display: flex;
        align-items: flex-start;
        gap: 14px;
        padding: 34px 22px;
        border-right: 1px solid var(--line-soft);
      }

      .home-feature:last-child {
        border-right: 0;
      }

      .home-feature-icon {
        width: 40px;
        height: 40px;
        flex-shrink: 0;
        display: grid;
        place-items: center;
        border-radius: var(--radius-sm);
        background: var(--brand-soft, #f7e9ec);
        color: var(--brand, #68172f);
      }

      .home-feature strong {
        display: block;
        font-size: 15px;
        font-weight: 700;
      }

      .home-feature p {
        margin-top: 5px;
        font-size: 13px;
        line-height: 1.6;
      }

      /* ==================================
         HOW IT WORKS — connected journey
      ================================== */
      .home-how {
        background: #fffaf7;
      }

      .home-journey-track {
        list-style: none;
        margin: 0;
        padding: 0;
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 20px;
      }

      .home-journey-card {
        position: relative;
        padding: 26px 22px;
        border: 1px solid var(--line);
        border-radius: var(--radius-md);
        background: var(--surface);
        transition: transform 200ms var(--ease), box-shadow 200ms var(--ease),
          border-color 200ms var(--ease);
      }

      .home-journey-card:hover {
        transform: translateY(-3px);
        border-color: #dbc3c9;
        box-shadow: 0 16px 36px rgba(68, 31, 41, 0.08);
      }

      .home-journey-number {
        width: 36px;
        height: 36px;
        display: grid;
        place-items: center;
        border: 1px solid #e3d1d5;
        border-radius: var(--radius-sm);
        color: var(--brand, #68172f);
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        font-size: 12px;
        font-weight: 800;
      }

      .home-journey-card h3 {
        margin-top: 18px;
        font-size: 17px;
        font-weight: 700;
      }

      .home-journey-card p {
        margin-top: 8px;
        font-size: 13px;
        line-height: 1.6;
      }

      .home-journey-arrow {
        position: absolute;
        top: 32px;
        right: -30px;
        z-index: 2;
        display: grid;
        place-items: center;
        width: 24px;
        height: 24px;
        color: #c8a7ae;
      }

      /* ==================================
         INSPIRATION
      ================================== */
      .home-inspiration {
        background: #f6f0ed;
      }

      .home-inspiration-grid {
        display: grid;
        grid-template-columns: minmax(260px, 0.7fr) minmax(0, 1.3fr);
        gap: 64px;
        align-items: center;
      }

      .home-inspiration-copy {
        max-width: 420px;
      }

      .home-inspiration-copy h2 {
        margin-top: 12px;
        font-size: clamp(30px, 3.4vw, 44px);
        line-height: 1.1;
        letter-spacing: -0.02em;
        font-weight: 500;
      }

      .home-inspiration-copy p {
        margin-top: 14px;
        font-size: 15px;
        line-height: 1.7;
      }

      .home-look-grid {
        display: grid;
        grid-template-columns: 1.15fr 0.85fr;
        grid-template-rows: repeat(2, 210px);
        gap: 14px;
      }

      .home-look-card {
        position: relative;
        margin: 0;
        overflow: hidden;
        border-radius: var(--radius-md);
        background: #ddd;
      }

      .home-look-large {
        grid-row: 1 / span 2;
      }

      .home-look-card img {
        width: 100%;
        height: 100%;
        display: block;
        object-fit: cover;
        transition: transform 500ms var(--ease);
      }

      .home-look-card:hover img {
        transform: scale(1.04);
      }

      .home-look-card::after {
        content: "";
        position: absolute;
        inset: 45% 0 0;
        background: linear-gradient(transparent, rgba(20, 8, 11, 0.7));
        pointer-events: none;
      }

      .home-look-card figcaption {
        position: absolute;
        z-index: 2;
        left: 18px;
        right: 18px;
        bottom: 16px;
        display: grid;
        gap: 3px;
        color: #fff;
      }

      .home-look-card figcaption span {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        font-size: 10px;
        font-weight: 800;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        opacity: 0.82;
      }

      .home-look-card figcaption strong {
        font-family: Georgia, serif;
        font-size: 20px;
      }

      /* ==================================
         COMPARISON
      ================================== */
      .home-comparison-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 20px;
        max-width: 860px;
        margin: 0 auto;
      }

      .home-comparison-col {
        padding: 30px 28px;
        border-radius: var(--radius-md);
        border: 1px solid var(--line);
      }

      .home-comparison-before {
        background: #faf6f4;
      }

      .home-comparison-after {
        background: var(--surface);
        border-color: #e3cdd3;
        box-shadow: 0 16px 40px rgba(104, 23, 47, 0.08);
      }

      .home-comparison-label {
        display: block;
        margin-bottom: 18px;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        font-size: 12px;
        font-weight: 800;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: var(--ink-soft);
      }

      .home-comparison-after .home-comparison-label {
        color: var(--brand, #68172f);
      }

      .home-comparison-col ul {
        list-style: none;
        margin: 0;
        padding: 0;
        display: grid;
        gap: 14px;
      }

      .home-comparison-col li {
        display: flex;
        align-items: flex-start;
        gap: 10px;
        font-size: 14px;
        line-height: 1.55;
      }

      .home-comparison-before svg {
        color: #b58e93;
        flex-shrink: 0;
        margin-top: 3px;
      }

      .home-comparison-after svg {
        color: var(--success, #4b9a63);
        flex-shrink: 0;
        margin-top: 3px;
      }

      /* ==================================
         PERSONALIZATION / EXPERIENCE
      ================================== */
      .home-experience-grid {
        display: grid;
        grid-template-columns: minmax(0, 0.9fr) minmax(380px, 1.1fr);
        gap: 80px;
        align-items: center;
      }

      .home-experience-copy {
        max-width: 480px;
      }

      .home-experience-copy h2 {
        margin-top: 12px;
        font-size: clamp(30px, 3.4vw, 44px);
        line-height: 1.1;
        letter-spacing: -0.02em;
        font-weight: 500;
      }

      .home-experience-copy > p {
        margin-top: 14px;
        font-size: 15px;
        line-height: 1.7;
      }

      .home-check-list {
        display: grid;
        gap: 12px;
        margin-top: 24px;
      }

      .home-check-row {
        display: flex;
        align-items: center;
        gap: 10px;
        color: var(--ink);
        font-size: 14px;
        font-weight: 600;
      }

      .home-check-row span {
        width: 22px;
        height: 22px;
        flex-shrink: 0;
        display: grid;
        place-items: center;
        border-radius: 999px;
        background: #edf5ef;
        color: var(--success, #4b9a63);
      }

      .home-conversation-card {
        padding: 22px;
        border: 1px solid var(--line);
        border-radius: var(--radius-lg);
        background: var(--surface);
        box-shadow: 0 20px 55px rgba(68, 30, 40, 0.07);
      }

      .home-conversation-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding-bottom: 14px;
        border-bottom: 1px solid var(--line-soft);
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 0.06em;
        color: #917c82;
        text-transform: uppercase;
      }

      .home-conversation-top span:first-child {
        display: inline-flex;
        align-items: center;
        gap: 6px;
      }

      .home-status-dot {
        width: 7px;
        height: 7px;
        border-radius: 999px;
        background: var(--success, #4d9b66);
      }

      .home-user-message {
        width: 82%;
        margin: 20px 0 16px auto;
        padding: 14px 16px;
        border-radius: 14px 14px 3px 14px;
        background: var(--brand, #68172f);
        color: #fff;
        font-size: 13px;
        line-height: 1.6;
      }

      .home-ai-message {
        width: 88%;
        display: flex;
        gap: 12px;
        padding: 15px;
        border: 1px solid var(--line-soft);
        border-radius: 14px 14px 14px 3px;
        background: #faf4f1;
      }

      .home-ai-avatar {
        width: 30px;
        height: 30px;
        flex-shrink: 0;
        display: grid;
        place-items: center;
        border-radius: var(--radius-sm);
        background: var(--brand-soft, #f7e9ec);
        color: var(--brand, #68172f);
      }

      .home-ai-message strong {
        color: var(--ink);
        font-family: Georgia, serif;
        font-size: 14px;
      }

      .home-ai-message p {
        margin-top: 4px;
        font-size: 13px;
        line-height: 1.6;
      }

      .home-plan-mini {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 8px;
        margin-top: 18px;
      }

      .home-plan-mini-item {
        padding: 11px;
        border: 1px solid var(--line-soft);
        border-radius: var(--radius-sm);
        background: var(--surface);
      }

      .home-plan-mini-item span {
        display: block;
        color: #99858a;
        font-size: 10px;
      }

      .home-plan-mini-item strong {
        display: block;
        margin-top: 3px;
        color: var(--brand, #68172f);
        font-size: 12px;
      }

      /* ==================================
         TRUST
      ================================== */
      .home-trust {
        background: #fffaf7;
      }

      .home-trust-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 20px;
      }

      .home-trust-card {
        padding: 28px 24px;
        border: 1px solid var(--line);
        border-radius: var(--radius-md);
        background: var(--surface);
      }

      .home-trust-card svg {
        color: var(--brand, #68172f);
      }

      .home-trust-card strong {
        display: block;
        margin-top: 14px;
        font-size: 15px;
        font-weight: 700;
      }

      .home-trust-card p {
        margin-top: 8px;
        font-size: 13px;
        line-height: 1.65;
      }

      /* ==================================
         FAQ
      ================================== */
      .home-faq-inner {
        max-width: 760px;
      }

      .home-faq-list {
        display: grid;
        gap: 10px;
      }

      .home-faq-item {
        border: 1px solid var(--line);
        border-radius: var(--radius-sm);
        background: var(--surface);
        overflow: hidden;
      }

      .home-faq-question {
        margin: 0;
        font-size: 15px;
      }

      .home-faq-question button {
        width: 100%;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        padding: 18px 20px;
        border: 0;
        background: transparent;
        color: var(--ink);
        font-family: inherit;
        font-size: 15px;
        font-weight: 600;
        text-align: left;
        cursor: pointer;
      }

      .home-faq-chevron {
        flex-shrink: 0;
        transition: transform 220ms var(--ease);
      }

      .home-faq-question button[aria-expanded="true"] .home-faq-chevron {
        transform: rotate(180deg);
      }

      .home-faq-answer {
        padding: 0 20px 18px;
        animation: home-fade 220ms var(--ease) both;
      }

      .home-faq-answer p {
        margin: 0;
        font-size: 14px;
        line-height: 1.7;
      }

      /* ==================================
         FINAL CTA
      ================================== */
      .home-final-section {
        padding-top: var(--gap-section);
        padding-bottom: 40px;
      }

      .home-final-cta {
        position: relative;
        overflow: hidden;
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 32px;
        padding: 46px 48px;
        border-radius: var(--radius-lg);
        background: linear-gradient(120deg, #481020, #711d37);
        color: #fff;
        box-shadow: 0 22px 55px rgba(72, 16, 32, 0.18);
      }

      .home-final-glow {
        position: absolute;
        width: 300px;
        height: 300px;
        top: -170px;
        right: 130px;
        border-radius: 999px;
        background: radial-gradient(
          circle,
          rgba(224, 184, 128, 0.18),
          transparent 68%
        );
      }

      .home-final-copy {
        position: relative;
        z-index: 2;
        max-width: 520px;
      }

      .home-final-cta h2 {
        margin-top: 10px;
        color: #fff;
        font-size: clamp(30px, 3.4vw, 42px);
        line-height: 1.08;
        font-weight: 500;
      }

      .home-final-cta p {
        margin-top: 12px;
        color: rgba(255, 255, 255, 0.72);
        font-size: 14px;
        line-height: 1.65;
      }

      .home-final-cta .home-btn-light {
        position: relative;
        z-index: 2;
      }

      .home-merchant-note {
        margin: 22px auto 0;
        max-width: 640px;
        text-align: center;
        color: #9a8b8f;
        font-size: 12px;
      }

      .home-merchant-note a {
        color: var(--brand, #68172f);
        font-weight: 600;
      }

      /* ==================================
         MOTION
      ================================== */
      @keyframes home-rise {
        from {
          opacity: 0;
          transform: translateY(14px);
        }
        to {
          opacity: 1;
          transform: translateY(0);
        }
      }

      @keyframes home-fade {
        from {
          opacity: 0;
        }
        to {
          opacity: 1;
        }
      }

      @media (prefers-reduced-motion: reduce) {
        .home-page *,
        .home-page *::before,
        .home-page *::after {
          animation-duration: 0.001ms !important;
          animation-iteration-count: 1 !important;
          transition-duration: 0.001ms !important;
          scroll-behavior: auto !important;
        }
      }

      /* ==================================
         RESPONSIVE
      ================================== */
      @media (max-width: 1080px) {
        .home-hero-grid {
          gap: 44px;
        }

        .home-value-grid {
          grid-template-columns: repeat(3, minmax(0, 1fr));
        }

        .home-comparison-grid,
        .home-trust-grid {
          gap: 16px;
        }
      }

      @media (max-width: 900px) {
        .home-journey-track {
          grid-template-columns: repeat(2, minmax(0, 1fr));
        }

        .home-journey-arrow {
          display: none;
        }

        .home-inspiration-grid,
        .home-experience-grid {
          grid-template-columns: 1fr;
          gap: 44px;
        }

        .home-inspiration-copy,
        .home-experience-copy {
          max-width: 640px;
        }
      }

      @media (max-width: 780px) {
        .home-hero-grid {
          grid-template-columns: 1fr;
          gap: 48px;
        }

        .home-hero-copy {
          max-width: 640px;
        }

        .home-preview-wrap {
          max-width: 480px;
          justify-self: stretch;
        }

        .home-value-grid {
          grid-template-columns: 1fr;
        }

        .home-feature {
          border-right: 0;
          border-bottom: 1px solid var(--line-soft);
        }

        .home-feature:last-child {
          border-bottom: 0;
        }

        .home-comparison-grid,
        .home-trust-grid {
          grid-template-columns: 1fr;
        }

        .home-look-grid {
          grid-template-columns: 1fr 1fr;
          grid-template-rows: 260px 170px;
        }

        .home-look-large {
          grid-column: 1 / span 2;
          grid-row: auto;
        }

        .home-final-cta {
          flex-direction: column;
          align-items: flex-start;
          padding: 36px;
        }
      }

      @media (max-width: 560px) {
        .home-page > section {
          padding-block: clamp(48px, 12vw, 64px);
        }

        .home-hero {
          padding-top: 40px;
        }

        .home-hero h1 {
          font-size: clamp(34px, 10vw, 42px);
        }

        .home-hero-description {
          font-size: 14px;
        }

        .home-hero-actions {
          flex-direction: column;
          align-items: stretch;
        }

        .home-journey-track {
          grid-template-columns: 1fr;
          position: relative;
          padding-left: 22px;
        }

        .home-journey-track::before {
          content: "";
          position: absolute;
          left: 6px;
          top: 8px;
          bottom: 8px;
          width: 2px;
          background: var(--line);
        }

        .home-journey-card {
          margin-left: 4px;
        }

        .home-journey-number {
          position: absolute;
          left: -34px;
          top: 26px;
          width: 26px;
          height: 26px;
          font-size: 10px;
          background: var(--surface);
        }

        .home-look-grid {
          grid-template-columns: 1fr;
          grid-template-rows: 260px 200px 200px;
        }

        .home-look-large {
          grid-column: auto;
        }

        .home-preview-item {
          grid-template-columns: 48px minmax(0, 1fr);
        }

        .home-preview-price {
          grid-column: 2;
        }

        .home-final-cta {
          border-radius: var(--radius-md);
          padding: 28px 22px;
        }

        .home-btn-light {
          width: 100%;
        }
      }
    `}</style>
  );
}