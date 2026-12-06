"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import {
  ArrowRight,
  Gem,
  Search,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

import {
  ShoppingPrompt,
} from "@/components/agent/shopping-prompt";

import {
  AgentStatus,
} from "@/components/agent/agent-status";

import {
  runAgent,
} from "@/lib/api/agent";

import {
  formatINR,
} from "@/lib/utils/currency";

import {
  useShoppingStore,
} from "@/store/shopping-store";


const SAMPLE_PROMPTS = [
  "Bhai ki shaadi hai, night function hai. Lavender lehenga already hai. Budget 10k hai. Jewellery premium chahiye but footwear aur clutch me paise bachane hain. Royal elegant look chahiye.",

  "College farewell hai, budget 5k. Elegant but minimal look chahiye.",

  "Diwali party ke liye festive elegant look under 8k chahiye.",
];


const SAMPLE_LABELS = [
  "Wedding",
  "Farewell",
  "Diwali",
];


export default function ShopPage() {
  const router = useRouter();

  const {
    prompt,
    setPrompt,
    setIntent,
    setPlan,
    setCart,

    isLoading,
    setLoading,

    error,
    setError,
  } = useShoppingStore();

  const [
    localPrompt,
    setLocalPrompt,
  ] = useState(
    prompt || SAMPLE_PROMPTS[0]
  );


  async function handleSubmit() {
    const cleanPrompt =
      localPrompt.trim();

    if (!cleanPrompt) {
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const result =
        await runAgent(
          cleanPrompt,
          true
        );

      setPrompt(cleanPrompt);

      setIntent(
        result.intent
      );

      setPlan(
        result.plan ?? null
      );

      setCart(
        result.cart ?? null
      );

      router.push(
        "/shop/plan"
      );
    } catch (
      requestError
    ) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "Unable to build your look."
      );
    } finally {
      setLoading(false);
    }
  }


  return (
    <main className="shop-page">
      <div className="shop-glow shop-glow-left" />
      <div className="shop-glow shop-glow-right" />

      <div className="oc-container shop-container">
        <header className="shop-heading">
          <div className="shop-eyebrow">
            <Sparkles size={14} />

            AI PERSONAL SHOPPER
          </div>

          <h1>
            Tell us the occasion.
            <span>
              We&apos;ll build the look.
            </span>
          </h1>

          <p>
            Share your budget, event,
            style and what you already
            own. OccasionCart searches
            the real merchant catalog
            and creates a complete,
            budget-aware look for you.
          </p>

          <div className="shop-trust-row">
            <span>
              <Search size={13} />
              Real catalog
            </span>

            <span>
              <ShieldCheck size={13} />
              Budget protected
            </span>

            <span>
              <Gem size={13} />
              Style matched
            </span>
          </div>
        </header>


        <div className="shop-layout">
          <section className="shop-main">
            <div className="shop-prompt-shell">
              <div className="shop-prompt-top">
                <div>
                  <span>
                    START YOUR LOOK
                  </span>

                  <h2>
                    What are you getting
                    ready for?
                  </h2>
                </div>

                <div className="shop-ai-mark">
                  <Sparkles
                    size={17}
                  />
                </div>
              </div>

              <ShoppingPrompt
                value={
                  localPrompt
                }
                loading={
                  isLoading
                }
                onChange={
                  setLocalPrompt
                }
                onSubmit={
                  handleSubmit
                }
              />

              <div className="shop-examples">
                <span>
                  Need inspiration?
                </span>

                <div>
                  {SAMPLE_PROMPTS.map(
                    (
                      sample,
                      index
                    ) => (
                      <button
                        key={
                          sample
                        }
                        type="button"
                        onClick={() =>
                          setLocalPrompt(
                            sample
                          )
                        }
                      >
                        <Sparkles
                          size={12}
                        />

                        {
                          SAMPLE_LABELS[
                            index
                          ]
                        }
                      </button>
                    )
                  )}
                </div>
              </div>
            </div>


            {isLoading && (
              <AgentStatus
                type="loading"
                message="Understanding your occasion, allocating your budget and searching the merchant catalog..."
              />
            )}

            {error && (
              <AgentStatus
                type="error"
                message={error}
              />
            )}


            <div className="shop-process">
              <ProcessStep
                number="01"
                title="Tell us naturally"
                description="No filters required. Describe the occasion like you would tell a stylist."
              />

              <div className="shop-process-line" />

              <ProcessStep
                number="02"
                title="AI curates"
                description="Products are selected only from the active merchant catalog."
              />

              <div className="shop-process-line" />

              <ProcessStep
                number="03"
                title="You stay in control"
                description="Review, refine and approve the exact cart before checkout."
              />
            </div>
          </section>


          <aside className="shop-sidebar">
            <div className="shop-side-card shop-guide">
              <div className="shop-side-icon">
                <Gem size={19} />
              </div>

              <span className="shop-side-label">
                BETTER RESULTS
              </span>

              <h3>
                What should I tell AI?
              </h3>

              <div className="shop-guide-list">
                <GuideItem>
                  Your occasion
                </GuideItem>

                <GuideItem>
                  Total budget
                </GuideItem>

                <GuideItem>
                  Existing outfit
                </GuideItem>

                <GuideItem>
                  Style preferences
                </GuideItem>

                <GuideItem>
                  Where to spend more
                  or save
                </GuideItem>
              </div>
            </div>


            <div className="shop-side-card shop-example-card">
              <span className="shop-side-label">
                EXAMPLE
              </span>

              <blockquote>
                “Bhai ki shaadi hai.
                Budget{" "}
                {formatINR(
                  1000000
                )}
                . Jewellery premium
                chahiye, footwear aur
                clutch economical.”
              </blockquote>

              <button
                type="button"
                onClick={() =>
                  setLocalPrompt(
                    SAMPLE_PROMPTS[0]
                  )
                }
              >
                Use this prompt

                <ArrowRight
                  size={14}
                />
              </button>
            </div>


            <div className="shop-side-card shop-safety-card">
              <div className="shop-safety-top">
                <ShieldCheck
                  size={19}
                />

                <strong>
                  You approve the cart.
                </strong>
              </div>

              <p>
                AI can recommend and
                refine products, but it
                cannot approve or pay
                for your cart.
              </p>
            </div>
          </aside>
        </div>
      </div>

      <ShopStyles />
    </main>
  );
}


function GuideItem({
  children,
}: {
  children:
    React.ReactNode;
}) {
  return (
    <div className="shop-guide-item">
      <span>✓</span>

      {children}
    </div>
  );
}


function ProcessStep({
  number,
  title,
  description,
}: {
  number: string;
  title: string;
  description: string;
}) {
  return (
    <article className="shop-process-step">
      <div>
        {number}
      </div>

      <strong>
        {title}
      </strong>

      <p>
        {description}
      </p>
    </article>
  );
}


function ShopStyles() {
  return (
    <style jsx global>{`
      .shop-page {
        position: relative;
        isolation: isolate;

        min-height: calc(
          100vh - 70px
        );

        overflow: hidden;

        padding:
          72px 0 110px;

        background:
          linear-gradient(
            180deg,
            #fffdfb 0%,
            #fbf6f3 48%,
            #fffdfb 100%
          );
      }


      .shop-glow {
        position: absolute;
        z-index: -1;

        border-radius: 999px;
        filter: blur(90px);

        pointer-events: none;
      }

      .shop-glow-left {
        width: 440px;
        height: 440px;

        left: -220px;
        top: 110px;

        background:
          rgba(
            120,
            37,
            63,
            0.09
          );
      }

      .shop-glow-right {
        width: 380px;
        height: 380px;

        right: -190px;
        top: 330px;

        background:
          rgba(
            214,
            172,
            149,
            0.16
          );
      }


      .shop-container {
        max-width: 1120px;
      }


      .shop-heading {
        max-width: 820px;

        margin:
          0 auto 52px;

        text-align: center;
      }


      .shop-eyebrow {
        width: fit-content;

        margin: 0 auto;

        display: inline-flex;
        align-items: center;
        gap: 7px;

        padding:
          7px 11px;

        border:
          1px solid
          #ead6d8;

        border-radius:
          999px;

        background:
          rgba(
            255,
            255,
            255,
            0.72
          );

        color:
          var(--brand);

        font-size: 10px;
        font-weight: 800;

        letter-spacing:
          0.12em;
      }


      .shop-heading h1 {
        margin:
          18px 0 14px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        font-size:
          clamp(
            46px,
            6vw,
            70px
          );

        font-weight: 500;

        line-height: 0.98;

        letter-spacing:
          -0.045em;

        color: #43111f;
      }


      .shop-heading h1 span {
        display: block;

        margin-top: 8px;

        color:
          #8b5361;
      }


      .shop-heading > p {
        max-width: 670px;

        margin: 0 auto;

        color:
          var(--muted);

        font-size: 15px;
        line-height: 1.75;
      }


      .shop-trust-row {
        display: flex;
        justify-content: center;
        flex-wrap: wrap;

        gap: 9px;

        margin-top: 20px;
      }


      .shop-trust-row span {
        display: inline-flex;
        align-items: center;
        gap: 6px;

        color:
          #765e63;

        font-size: 11px;
      }


      .shop-layout {
        display: grid;

        grid-template-columns:
          minmax(0, 1fr)
          300px;

        gap: 24px;

        align-items: start;
      }


      .shop-main {
        min-width: 0;

        display: grid;
        gap: 18px;
      }


      .shop-prompt-shell {
        overflow: hidden;

        border:
          1px solid
          #e8d8d5;

        border-radius:
          22px;

        background:
          rgba(
            255,
            255,
            255,
            0.88
          );

        box-shadow:
          0 22px 70px
          rgba(
            72,
            35,
            44,
            0.08
          );

        backdrop-filter:
          blur(10px);
      }


      .shop-prompt-top {
        display: flex;
        align-items:
          flex-start;
        justify-content:
          space-between;

        gap: 20px;

        padding:
          25px 27px 5px;
      }


      .shop-prompt-top span {
        color:
          var(--brand);

        font-size: 9px;
        font-weight: 800;

        letter-spacing:
          0.12em;
      }


      .shop-prompt-top h2 {
        margin:
          6px 0 0;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        font-size: 28px;
        font-weight: 500;

        color: #43111f;
      }


      .shop-ai-mark {
        width: 40px;
        height: 40px;

        flex-shrink: 0;

        display: grid;
        place-items: center;

        border-radius:
          12px;

        background:
          #f8edef;

        color:
          var(--brand);
      }


      /*
       * ShoppingPrompt already has its
       * own card class. Inside this
       * premium shell we flatten it.
       */
.shop-prompt-shell
  form.oc-card {
  border: 0 !important;
  border-radius: 0 !important;
  box-shadow: none !important;
  background:
    transparent !important;
}




      .shop-examples {
        display: flex;
        align-items: center;

        gap: 12px;

        padding:
          0 27px 25px;

        flex-wrap: wrap;
      }


      .shop-examples > span {
        color:
          var(--muted);

        font-size: 10px;
      }


      .shop-examples > div {
        display: flex;
        flex-wrap: wrap;

        gap: 7px;
      }


      .shop-examples button {
        display: inline-flex;
        align-items: center;

        gap: 5px;

        padding:
          7px 10px;

        border:
          1px solid
          #eadbd8;

        border-radius:
          999px;

        background:
          #fffdfb;

        color:
          #75515b;

        cursor: pointer;

        font-size: 10px;

        transition:
          background 150ms ease,
          border-color 150ms ease,
          transform 150ms ease;
      }


      .shop-examples button:hover {
        transform:
          translateY(-1px);

        border-color:
          #d8b7be;

        background:
          #fbf0f2;
      }


      .shop-sidebar {
        display: grid;
        gap: 14px;
      }


      .shop-side-card {
        border:
          1px solid
          #e9dad6;

        border-radius:
          17px;

        padding: 21px;

        background:
          rgba(
            255,
            255,
            255,
            0.82
          );

        box-shadow:
          0 12px 35px
          rgba(
            72,
            35,
            44,
            0.035
          );
      }


      .shop-side-icon {
        width: 38px;
        height: 38px;

        margin-bottom:
          16px;

        display: grid;
        place-items: center;

        border-radius:
          11px;

        background:
          var(--brand-soft);

        color:
          var(--brand);
      }


      .shop-side-label {
        display: block;

        color:
          var(--brand);

        font-size: 9px;
        font-weight: 800;

        letter-spacing:
          0.11em;
      }


      .shop-guide h3 {
        margin:
          6px 0 16px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        font-size: 23px;
        font-weight: 500;

        color: #43111f;
      }


      .shop-guide-list {
        display: grid;
        gap: 9px;
      }


      .shop-guide-item {
        display: flex;
        align-items: center;

        gap: 8px;

        color:
          #6f6062;

        font-size: 12px;
      }


      .shop-guide-item span {
        width: 19px;
        height: 19px;

        display: grid;
        place-items: center;

        border-radius:
          999px;

        background:
          #edf6ef;

        color:
          #347249;

        font-size: 10px;
        font-weight: 800;
      }


      .shop-example-card {
        background:
          linear-gradient(
            145deg,
            #6f263c,
            #521627
          );

        border-color:
          transparent;

        color: white;
      }


      .shop-example-card
        .shop-side-label {
        color:
          #e9cbd2;
      }


      .shop-example-card
        blockquote {
        margin:
          13px 0 17px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        font-size: 17px;
        line-height: 1.55;
      }


      .shop-example-card
        button {
        padding: 0;

        border: 0;

        display:
          inline-flex;

        align-items:
          center;

        gap: 5px;

        background:
          transparent;

        color:
          #f3dfe4;

        cursor: pointer;

        font-size: 11px;
        font-weight: 700;
      }


      .shop-safety-card {
        background:
          #f8f3ef;
      }


      .shop-safety-top {
        display: flex;
        align-items: center;

        gap: 8px;

        color:
          var(--brand);

        font-size: 12px;
      }


      .shop-safety-card p {
        margin:
          8px 0 0;

        color:
          var(--muted);

        font-size: 11px;
        line-height: 1.6;
      }


      .shop-process {
        display: grid;

        grid-template-columns:
          1fr
          32px
          1fr
          32px
          1fr;

        align-items: start;

        gap: 10px;

        padding:
          20px 4px 0;
      }


      .shop-process-step {
        text-align: center;
      }


      .shop-process-step
        > div {
        width: 31px;
        height: 31px;

        margin:
          0 auto 9px;

        display: grid;
        place-items: center;

        border-radius:
          999px;

        background:
          #f2e4e7;

        color:
          var(--brand);

        font-size: 9px;
        font-weight: 800;
      }


      .shop-process-step strong {
        display: block;

        color: #5d3841;

        font-size: 11px;
      }


      .shop-process-step p {
        margin:
          5px 0 0;

        color:
          var(--muted);

        font-size: 9px;
        line-height: 1.5;
      }


      .shop-process-line {
        height: 1px;

        margin-top: 15px;

        background:
          #dec9ce;
      }


      @media (
        max-width: 900px
      ) {
        .shop-layout {
          grid-template-columns:
            1fr;
        }

        .shop-sidebar {
          grid-template-columns:
            repeat(
              3,
              minmax(0, 1fr)
            );
        }
      }


      @media (
        max-width: 700px
      ) {
        .shop-page {
          padding:
            45px 0 85px;
        }

        .shop-heading {
          margin-bottom:
            36px;
        }

        .shop-heading h1 {
          font-size:
            clamp(
              40px,
              11vw,
              52px
            );
        }

        .shop-sidebar {
          grid-template-columns:
            1fr;
        }

        .shop-process {
          grid-template-columns:
            1fr;

          gap: 12px;
        }

        .shop-process-line {
          width: 1px;
          height: 20px;

          margin: 0 auto;

          background:
            #dec9ce;
        }

        .shop-process-step {
          max-width: 280px;

          margin: 0 auto;
        }
      }


      @media (
        max-width: 480px
      ) {
        .shop-page {
          padding-top:
            32px;
        }

        .shop-heading h1 {
          font-size:
            39px;

          line-height: 1.02;
        }

        .shop-heading > p {
          font-size:
            13px;
        }

        .shop-trust-row {
          gap: 7px 12px;
        }

        .shop-prompt-top {
          padding:
            20px 18px 3px;
        }

        .shop-prompt-top h2 {
          font-size:
            23px;
        }

        .shop-ai-mark {
          width: 35px;
          height: 35px;
        }

        .shop-examples {
          padding:
            0 18px 20px;
        }
      }
    `}</style>
  );
}