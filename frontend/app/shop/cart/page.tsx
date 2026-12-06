"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import {
  ArrowLeft,
  CheckCircle2,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

import { IntentSummary } from "@/components/agent/intent-summary";
import { RefinementChat } from "@/components/agent/refinement-chat";
import { AgentStatus } from "@/components/agent/agent-status";

import { CartItem } from "@/components/cart/cart-item";
import { CartSummary } from "@/components/cart/cart-summary";
import { ApprovalBanner } from "@/components/cart/approval-banner";

import { refineCart } from "@/lib/api/agent";

import {
  useShoppingStore,
} from "@/store/shopping-store";


export default function CartPage() {
  const router = useRouter();

  const {
    intent,
    cart,
    setCart,
  } = useShoppingStore();

  const [
    refinementMessage,
    setRefinementMessage,
  ] = useState("");

  const [
    isRefining,
    setIsRefining,
  ] = useState(false);

  const [
    statusMessage,
    setStatusMessage,
  ] = useState<string | null>(
    null
  );

  const [
    error,
    setError,
  ] = useState<string | null>(
    null
  );


  if (!cart) {
    return (
      <main className="cart-empty">
        <div className="cart-empty-card">
          <div className="cart-empty-icon">
            <Sparkles size={24} />
          </div>

          <span>
            NO ACTIVE CART
          </span>

          <h1>
            Your curated cart
            will appear here.
          </h1>

          <p>
            Start with your occasion
            and let OccasionCart AI
            create a complete,
            budget-aware look first.
          </p>

          <button
            onClick={() =>
              router.push("/shop")
            }
          >
            Start Shopping
          </button>
        </div>

        <CartPageStyles />
      </main>
    );
  }


  async function handleRefine() {
    if (!cart) {
      return;
    }

    const message =
      refinementMessage.trim();

    if (!message) {
      return;
    }

    setIsRefining(true);
    setError(null);
    setStatusMessage(null);

    try {
      const result =
        await refineCart(
          cart.session_id,
          message
        );

      setCart(result.cart);

      setStatusMessage(
        result.message
      );

      setRefinementMessage("");
    } catch (
      requestError
    ) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "Unable to refine your cart."
      );
    } finally {
      setIsRefining(false);
    }
  }


  return (
    <main className="cart-page">
      <div className="cart-glow cart-glow-left" />
      <div className="cart-glow cart-glow-right" />

      <div className="oc-container cart-container">
        <button
          className="cart-back"
          onClick={() =>
            router.push(
              "/shop/plan"
            )
          }
        >
          <ArrowLeft size={15} />
          Back to plan
        </button>


        <header className="cart-heading">
          <div className="cart-eyebrow">
            <Sparkles size={13} />
            YOUR CURATED CART
          </div>

          <h1>
            Review your look.
            <span>
              Refine it your way.
            </span>
          </h1>

          <p>
            Every item is selected
            from the merchant catalog.
            Ask AI to make a category
            more premium, more
            economical, different or
            remove it entirely.
          </p>

          <div className="cart-heading-meta">
            <span>
              <CheckCircle2 size={13} />
              Catalog-backed
            </span>

            <span>
              <ShieldCheck size={13} />
              Approval required
            </span>

            <span>
              <Sparkles size={13} />
              AI-refinable
            </span>
          </div>
        </header>


        <div className="cart-layout">
          <section className="cart-main">
            {intent && (
              <div className="cart-intent-wrap">
                <div className="cart-section-label">
                  YOUR REQUEST
                </div>

                <IntentSummary
                  intent={intent}
                />
              </div>
            )}


            <div className="cart-products">
              <div className="cart-products-header">
                <div>
                  <span>
                    CURRENT CART
                  </span>

                  <h2>
                    Your selected pieces
                  </h2>

                  <p>
                    {cart.items.length}{" "}
                    {cart.items.length ===
                    1
                      ? "item"
                      : "items"}{" "}
                    in this version.
                  </p>
                </div>

                <div className="cart-version">
                  <span>
                    VERSION
                  </span>

                  <strong>
                    #{cart.cart_version}
                  </strong>
                </div>
              </div>

              <div className="cart-products-list">
                {cart.items.map(
                  (item) => (
                    <CartItem
                      key={
                        item.product_id
                      }
                      item={item}
                    />
                  )
                )}
              </div>
            </div>


            <div className="cart-refine-shell">
              <div className="cart-refine-heading">
                <div>
                  <span>
                    REFINE WITH AI
                  </span>

                  <h2>
                    Want to change
                    something?
                  </h2>

                  <p>
                    Try something like
                    “Jewellery aur
                    premium karo” or
                    “Footwear cheaper
                    kar do”.
                  </p>
                </div>

                <div className="cart-refine-icon">
                  <Sparkles size={17} />
                </div>
              </div>

              <RefinementChat
                value={
                  refinementMessage
                }
                loading={
                  isRefining
                }
                onChange={
                  setRefinementMessage
                }
                onSubmit={
                  handleRefine
                }
              />
            </div>


            {statusMessage && (
              <AgentStatus
                type="success"
                message={
                  statusMessage
                }
              />
            )}

            {error && (
              <AgentStatus
                type="error"
                message={error}
              />
            )}
          </section>


          <aside className="cart-sidebar">
            <div className="cart-summary-shell">
              <div className="cart-summary-title">
                <span>
                  BUDGET SUMMARY
                </span>

                <h2>
                  Your allocation
                </h2>
              </div>

              <CartSummary
                cart={cart}
              />
            </div>

            <div className="cart-approval-shell">
              <ApprovalBanner
                onApprove={() =>
                  router.push(
                    "/shop/approval"
                  )
                }
              />
            </div>

            <div className="cart-trust-note">
              <ShieldCheck
                size={17}
              />

              <div>
                <strong>
                  You stay in control.
                </strong>

                <p>
                  AI can curate and
                  refine, but checkout
                  starts only after
                  your approval.
                </p>
              </div>
            </div>
          </aside>
        </div>
      </div>

      <CartPageStyles />
    </main>
  );
}


function CartPageStyles() {
  return (
    <style jsx global>{`
      .cart-page {
        position: relative;
        isolation: isolate;

        min-height: 100vh;

        overflow: hidden;

        padding:
          42px 0 110px;

        background:
          linear-gradient(
            180deg,
            #fffdfb 0%,
            #faf5f2 55%,
            #fffdfb 100%
          );
      }


      .cart-glow {
        position: absolute;

        z-index: -1;

        border-radius:
          999px;

        filter:
          blur(100px);

        pointer-events: none;
      }


      .cart-glow-left {
        width: 370px;
        height: 370px;

        left: -190px;
        top: 210px;

        background:
          rgba(
            112,
            38,
            58,
            0.08
          );
      }


      .cart-glow-right {
        width: 320px;
        height: 320px;

        right: -170px;
        top: 540px;

        background:
          rgba(
            223,
            178,
            151,
            0.15
          );
      }


      .cart-container {
        max-width: 1180px;
      }


      .cart-back {
        padding: 0;

        border: 0;

        background:
          transparent;

        color:
          var(--muted);

        cursor: pointer;

        display:
          inline-flex;

        align-items:
          center;

        gap: 7px;

        font-size: 11px;
        font-weight: 650;
      }


      .cart-back:hover {
        color:
          var(--brand);
      }


      .cart-heading {
        max-width: 800px;

        margin:
          34px 0 42px;
      }


      .cart-eyebrow {
        width: fit-content;

        display:
          inline-flex;

        align-items:
          center;

        gap: 6px;

        padding:
          7px 10px;

        border:
          1px solid
          #ead7db;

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

        font-size: 9px;
        font-weight: 800;

        letter-spacing:
          0.11em;
      }


      .cart-heading h1 {
        margin:
          16px 0 11px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        font-size:
          clamp(
            46px,
            5vw,
            64px
          );

        font-weight: 500;

        line-height: 1;

        letter-spacing:
          -0.045em;

        color: #43111f;
      }


      .cart-heading h1 span {
        display: block;

        margin-top: 7px;

        color:
          #865260;
      }


      .cart-heading > p {
        max-width: 680px;

        margin: 0;

        color:
          var(--muted);

        font-size: 14px;
        line-height: 1.7;
      }


      .cart-heading-meta {
        display: flex;

        flex-wrap: wrap;

        gap: 14px;

        margin-top: 17px;
      }


      .cart-heading-meta span {
        display:
          inline-flex;

        align-items:
          center;

        gap: 5px;

        color:
          #765d63;

        font-size: 10px;
      }


      .cart-layout {
        display: grid;

        grid-template-columns:
          minmax(0, 1fr)
          330px;

        gap: 27px;

        align-items:
          start;
      }


      .cart-main {
        min-width: 0;

        display: grid;

        gap: 21px;
      }


      .cart-section-label {
        margin:
          0 0 8px 3px;

        color:
          var(--brand);

        font-size: 9px;
        font-weight: 800;

        letter-spacing:
          0.11em;
      }


      .cart-intent-wrap
        .oc-card {
        border:
          1px solid
          #eadbd8;

        border-radius:
          16px;

        background:
          rgba(
            255,
            255,
            255,
            0.86
          );

        box-shadow:
          0 12px 35px
          rgba(
            65,
            32,
            39,
            0.04
          );
      }


      .cart-products {
        padding: 24px;

        border:
          1px solid
          #eadbd8;

        border-radius:
          18px;

        background:
          rgba(
            255,
            255,
            255,
            0.9
          );

        box-shadow:
          0 16px 45px
          rgba(
            65,
            32,
            39,
            0.05
          );
      }


      .cart-products-header {
        display: flex;

        justify-content:
          space-between;

        align-items:
          flex-start;

        gap: 20px;

        margin-bottom: 18px;
      }


      .cart-products-header
        > div:first-child
        > span {
        color:
          var(--brand);

        font-size: 9px;
        font-weight: 800;

        letter-spacing:
          0.11em;
      }


      .cart-products-header h2 {
        margin:
          5px 0 5px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        font-size: 27px;

        font-weight: 500;

        color: #43111f;
      }


      .cart-products-header p {
        margin: 0;

        color:
          var(--muted);

        font-size: 10px;
      }


      .cart-version {
        min-width: 72px;

        padding:
          9px 11px;

        border:
          1px solid
          #eadbd8;

        border-radius:
          10px;

        background:
          #fffdfb;

        text-align: center;
      }


      .cart-version span {
        display: block;

        color:
          var(--muted);

        font-size: 8px;
        font-weight: 800;

        letter-spacing:
          0.08em;
      }


      .cart-version strong {
        display: block;

        margin-top: 3px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        color:
          var(--brand);

        font-size: 18px;
      }


      .cart-products-list {
        display: grid;

        gap: 12px;
      }


      .cart-refine-shell {
        overflow: hidden;

        border:
          1px solid
          #e7d7d4;

        border-radius:
          18px;

        background:
          rgba(
            255,
            255,
            255,
            0.9
          );

        box-shadow:
          0 16px 45px
          rgba(
            65,
            32,
            39,
            0.045
          );
      }


      .cart-refine-heading {
        display: flex;

        justify-content:
          space-between;

        align-items:
          flex-start;

        gap: 20px;

        padding:
          22px 23px 4px;
      }


      .cart-refine-heading span {
        color:
          var(--brand);

        font-size: 9px;
        font-weight: 800;

        letter-spacing:
          0.11em;
      }


      .cart-refine-heading h2 {
        margin:
          5px 0 5px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        color:
          #43111f;

        font-size: 24px;

        font-weight: 500;
      }


      .cart-refine-heading p {
        max-width: 520px;

        margin: 0;

        color:
          var(--muted);

        font-size: 10px;

        line-height: 1.55;
      }


      .cart-refine-icon {
        width: 38px;
        height: 38px;

        flex-shrink: 0;

        display: grid;

        place-items:
          center;

        border-radius:
          11px;

        background:
          var(--brand-soft);

        color:
          var(--brand);
      }


      .cart-refine-shell
        .oc-card {
        border: 0 !important;

        border-radius:
          0 !important;

        box-shadow:
          none !important;

        background:
          transparent !important;
      }


      .cart-sidebar {
        position: sticky;

        top: 92px;

        display: grid;

        gap: 15px;
      }


      .cart-summary-shell {
        padding: 20px;

        border:
          1px solid
          #e7d7d4;

        border-radius:
          18px;

        background:
          rgba(
            255,
            255,
            255,
            0.92
          );

        box-shadow:
          0 17px 48px
          rgba(
            66,
            32,
            40,
            0.065
          );
      }


      .cart-summary-title
        > span {
        color:
          var(--brand);

        font-size: 9px;

        font-weight: 800;

        letter-spacing:
          0.11em;
      }


      .cart-summary-title h2 {
        margin:
          5px 0 13px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        color:
          #43111f;

        font-size: 22px;

        font-weight: 500;
      }


      .cart-summary-shell
        .oc-card {
        border: 0 !important;

        padding: 0 !important;

        box-shadow:
          none !important;

        background:
          transparent !important;
      }


      .cart-approval-shell {
        border-radius:
          17px;

        overflow: hidden;
      }


      .cart-trust-note {
        display: flex;

        gap: 9px;

        padding: 15px;

        border:
          1px solid
          #e8ded9;

        border-radius:
          13px;

        background:
          #f8f3ef;

        color:
          var(--brand);
      }


      .cart-trust-note
        > svg {
        flex-shrink: 0;

        margin-top: 1px;
      }


      .cart-trust-note strong {
        display: block;

        font-size: 10px;
      }


      .cart-trust-note p {
        margin:
          3px 0 0;

        color:
          var(--muted);

        font-size: 8px;

        line-height: 1.5;
      }


      .cart-empty {
        min-height:
          calc(
            100vh - 70px
          );

        display: grid;

        place-items: center;

        padding: 30px;

        background:
          #fbf6f3;
      }


      .cart-empty-card {
        width: 100%;

        max-width: 520px;

        padding:
          44px 35px;

        border:
          1px solid
          #eadad7;

        border-radius:
          20px;

        background:
          white;

        text-align: center;

        box-shadow:
          0 20px 60px
          rgba(
            70,
            34,
            43,
            0.07
          );
      }


      .cart-empty-icon {
        width: 48px;
        height: 48px;

        margin:
          0 auto 14px;

        display: grid;

        place-items:
          center;

        border-radius:
          999px;

        background:
          var(--brand-soft);

        color:
          var(--brand);
      }


      .cart-empty-card > span {
        color:
          var(--brand);

        font-size: 9px;

        font-weight: 800;

        letter-spacing:
          0.11em;
      }


      .cart-empty-card h1 {
        margin:
          10px 0 9px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        color:
          #43111f;
      }


      .cart-empty-card p {
        max-width: 380px;

        margin:
          0 auto;

        color:
          var(--muted);

        font-size: 12px;

        line-height: 1.6;
      }


      .cart-empty-card button {
        min-height: 44px;

        margin-top: 20px;

        padding:
          0 17px;

        border: 0;

        border-radius:
          10px;

        background:
          var(--brand);

        color: white;

        cursor: pointer;

        font-weight: 700;
      }


      @media (
        max-width: 900px
      ) {
        .cart-layout {
          grid-template-columns:
            1fr;
        }

        .cart-sidebar {
          position: static;
        }
      }


      @media (
        max-width: 650px
      ) {
        .cart-page {
          padding:
            30px 0 85px;
        }

        .cart-heading {
          margin:
            28px 0 32px;
        }

        .cart-heading h1 {
          font-size: 40px;
        }

        .cart-products {
          padding: 17px;
        }

        .cart-products-header {
          flex-direction:
            column;
        }

        .cart-version {
          display: flex;

          align-items:
            baseline;

          gap: 5px;

          min-width: 0;

          text-align: left;
        }

        .cart-refine-heading {
          padding:
            18px 18px 3px;
        }
      }
    `}</style>
  );
}