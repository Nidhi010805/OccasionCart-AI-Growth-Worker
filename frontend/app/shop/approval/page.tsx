"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";

import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  LockKeyhole,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

import {
  ProductImage,
} from "@/components/products/product-image";

import {
  approveCart,
} from "@/lib/api/approvals";

import {
  formatINR,
} from "@/lib/utils/currency";

import {
  useShoppingStore,
} from "@/store/shopping-store";


export default function ApprovalPage() {
  const router = useRouter();

  const {
    cart,
    intent,
    setApproval,
  } = useShoppingStore();

  const [
    isApproving,
    setIsApproving,
  ] = useState(false);

  const [
    error,
    setError,
  ] = useState<string | null>(
    null
  );


  async function handleApprove() {
    if (!cart) {
      return;
    }

    setIsApproving(true);
    setError(null);

    try {
      const approval =
        await approveCart(
          cart.cart_id
        );

      setApproval(approval);

      router.push(
        "/shop/checkout"
      );
    } catch (
      requestError
    ) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "Unable to approve cart."
      );
    } finally {
      setIsApproving(false);
    }
  }


  if (!cart) {
    return (
      <main className="approval-empty">
        <div className="approval-empty-card">
          <div className="approval-empty-icon">
            <ShieldCheck size={24} />
          </div>

          <span>
            NOTHING TO APPROVE
          </span>

          <h1>
            Build your cart first.
          </h1>

          <p>
            OccasionCart needs an active
            curated cart before you can
            review and approve a final
            shopping amount.
          </p>

          <button
            onClick={() =>
              router.push("/shop")
            }
          >
            Start Shopping
            <ArrowRight size={16} />
          </button>
        </div>

        <ApprovalStyles />
      </main>
    );
  }


  return (
    <main className="approval-page">
      <div className="approval-glow approval-glow-left" />
      <div className="approval-glow approval-glow-right" />

      <div className="oc-container approval-container">
        <button
          className="approval-back"
          onClick={() =>
            router.push(
              "/shop/cart"
            )
          }
        >
          <ArrowLeft size={15} />
          Back to cart
        </button>


        <header className="approval-heading">
          <div className="approval-eyebrow">
            <ShieldCheck size={13} />
            EXPLICIT HUMAN CONSENT
          </div>

          <h1>
            Review before
            <span> you approve.</span>
          </h1>

          <p>
            AI built this cart, but
            payment cannot proceed until
            you approve this exact cart
            version and exact amount.
          </p>

          <div className="approval-heading-meta">
            <span>
              <CheckCircle2 size={13} />
              Exact cart version
            </span>

            <span>
              <LockKeyhole size={13} />
              No payment yet
            </span>

            <span>
              <ShieldCheck size={13} />
              Backend validated
            </span>
          </div>
        </header>


        <div className="approval-grid">
          <section className="approval-left">
            <div className="approval-cart-card">
              <div className="approval-cart-header">
                <div>
                  <span>
                    CART TO APPROVE
                  </span>

                  <h2>
                    Final selected items
                  </h2>
                </div>

                <div className="approval-version">
                  <span>
                    VERSION
                  </span>

                  <strong>
                    #{cart.cart_version}
                  </strong>
                </div>
              </div>


              <div className="approval-status-row">
                <div className="approval-valid">
                  <CheckCircle2
                    size={15}
                  />

                  {cart.within_budget
                    ? "Within budget"
                    : "Budget needs attention"}
                </div>

                <span>
                  {cart.items.length}{" "}
                  {cart.items.length === 1
                    ? "item"
                    : "items"}
                </span>
              </div>


              <div className="approval-items">
                {cart.items.map(
                  (item) => (
                    <article
                      key={
                        item.product_id
                      }
                      className="approval-item"
                    >
                      <div className="approval-item-image">
                        <ProductImage
                          imageUrl={
                            item.image_url
                          }
                          name={
                            item.name
                          }
                          category={
                            item.category
                          }
                          size="lg"
                        />
                      </div>

                      <div className="approval-item-main">
                        <div className="approval-item-top">
                          <span>
                            {
                              item.category
                            }
                          </span>

                          <small>
                            {item.sku}
                          </small>
                        </div>

                        <h3>
                          {item.name}
                        </h3>

                        <div className="approval-item-meta">
                          {item.primary_color && (
                            <span>
                              {
                                item.primary_color
                              }
                            </span>
                          )}

                          <span>
                            Qty{" "}
                            {
                              item.quantity
                            }
                          </span>
                        </div>
                      </div>

                      <div className="approval-item-price">
                        <span>
                          ITEM TOTAL
                        </span>

                        <strong>
                          {formatINR(
                            item.line_total_paise
                          )}
                        </strong>
                      </div>
                    </article>
                  )
                )}
              </div>
            </div>


            <div className="approval-context">
              <div className="approval-context-head">
                <div className="approval-context-icon">
                  <Sparkles
                    size={17}
                  />
                </div>

                <div>
                  <span>
                    AI CONTEXT
                  </span>

                  <h3>
                    Why this cart was built
                  </h3>
                </div>
              </div>

              <p>
                {intent?.occasion
                  ? `Occasion: ${intent.occasion}`
                  : "Occasion not specified"}

                {intent?.event_time
                  ? ` • ${intent.event_time}`
                  : ""}
              </p>

              {intent?.style_preferences?.length ? (
                <div className="approval-context-tags">
                  {intent.style_preferences.map(
                    (style) => (
                      <span
                        key={style}
                      >
                        {style}
                      </span>
                    )
                  )}
                </div>
              ) : null}

              <div className="approval-policy-note">
                <ShieldCheck
                  size={15}
                />

                <p>
                  AI can recommend and
                  refine products, but
                  backend policy controls
                  cart validity and only
                  you can approve the
                  final version.
                </p>
              </div>
            </div>
          </section>


          <aside className="approval-summary-column">
            <div className="approval-summary">
              <div className="approval-summary-head">
                <div>
                  <span>
                    APPROVAL SUMMARY
                  </span>

                  <h2>
                    Your consent
                  </h2>
                </div>

                <ShieldCheck
                  size={19}
                />
              </div>


              <div className="approval-summary-row">
                <span>
                  Items
                </span>

                <strong>
                  {cart.items.length}
                </strong>
              </div>

              <div className="approval-summary-row">
                <span>
                  Cart version
                </span>

                <strong>
                  #{cart.cart_version}
                </strong>
              </div>

              <div className="approval-summary-row">
                <span>
                  Budget
                </span>

                <strong>
                  {formatINR(
                    cart.budget_paise
                  )}
                </strong>
              </div>

              <div className="approval-summary-row">
                <span>
                  Remaining
                </span>

                <strong className="approval-remaining">
                  {formatINR(
                    cart.remaining_paise
                  )}
                </strong>
              </div>


              <div className="approval-total">
                <span>
                  Amount to approve
                </span>

                <strong>
                  {formatINR(
                    cart.total_paise
                  )}
                </strong>

                <small>
                  This is the exact amount
                  that checkout will
                  validate again.
                </small>
              </div>


              <div className="approval-security">
                <LockKeyhole
                  size={18}
                />

                <div>
                  <strong>
                    What happens next?
                  </strong>

                  <p>
                    Checkout validates
                    stock, price, budget,
                    cart version and this
                    exact approved amount
                    again before payment.
                  </p>
                </div>
              </div>


              {error && (
                <div className="approval-error">
                  {error}
                </div>
              )}


              <button
                className="approval-submit"
                disabled={
                  isApproving
                }
                onClick={
                  handleApprove
                }
              >
                {isApproving ? (
                  <>
                    <span className="approval-loader" />
                    Approving...
                  </>
                ) : (
                  <>
                    Approve{" "}
                    {formatINR(
                      cart.total_paise
                    )}

                    <ArrowRight
                      size={16}
                    />
                  </>
                )}
              </button>


              <p className="approval-consent-copy">
                By approving, you consent
                to this exact cart version
                and amount. No payment is
                initiated yet.
              </p>
            </div>
          </aside>
        </div>
      </div>

      <ApprovalStyles />
    </main>
  );
}


function ApprovalStyles() {
  return (
    <style jsx global>{`
      .approval-page {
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


      .approval-glow {
        position: absolute;

        z-index: -1;

        border-radius:
          999px;

        filter:
          blur(100px);

        pointer-events: none;
      }


      .approval-glow-left {
        width: 360px;
        height: 360px;

        left: -190px;
        top: 220px;

        background:
          rgba(
            112,
            38,
            58,
            0.08
          );
      }


      .approval-glow-right {
        width: 320px;
        height: 320px;

        right: -170px;
        top: 530px;

        background:
          rgba(
            223,
            178,
            151,
            0.15
          );
      }


      .approval-container {
        max-width:
          1180px;
      }


      .approval-back {
        padding: 0;

        border: 0;

        display:
          inline-flex;

        align-items:
          center;

        gap: 7px;

        background:
          transparent;

        color:
          var(--muted);

        cursor: pointer;

        font-size: 11px;
        font-weight: 650;
      }


      .approval-back:hover {
        color:
          var(--brand);
      }


      .approval-heading {
        max-width: 780px;

        margin:
          34px 0 42px;
      }


      .approval-eyebrow {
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


      .approval-heading h1 {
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

        color:
          #43111f;
      }


      .approval-heading h1 span {
        color:
          #865260;
      }


      .approval-heading > p {
        max-width: 660px;

        margin: 0;

        color:
          var(--muted);

        font-size: 14px;

        line-height: 1.7;
      }


      .approval-heading-meta {
        display: flex;

        flex-wrap: wrap;

        gap: 14px;

        margin-top:
          17px;
      }


      .approval-heading-meta
        span {
        display:
          inline-flex;

        align-items:
          center;

        gap: 5px;

        color:
          #765d63;

        font-size: 10px;
      }


      .approval-grid {
        display: grid;

        grid-template-columns:
          minmax(0, 1fr)
          350px;

        gap: 27px;

        align-items:
          start;
      }


      .approval-left {
        min-width: 0;

        display: grid;

        gap: 18px;
      }


      .approval-cart-card,
      .approval-context,
      .approval-summary {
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


      .approval-cart-card {
        padding: 24px;
      }


      .approval-cart-header {
        display: flex;

        justify-content:
          space-between;

        align-items:
          flex-start;

        gap: 20px;

        margin-bottom:
          13px;
      }


      .approval-cart-header
        > div:first-child
        > span {
        color:
          var(--brand);

        font-size: 9px;
        font-weight: 800;

        letter-spacing:
          0.11em;
      }


      .approval-cart-header h2 {
        margin:
          5px 0 0;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        font-size: 27px;

        font-weight: 500;

        color:
          #43111f;
      }


      .approval-version {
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

        text-align:
          center;
      }


      .approval-version span {
        display: block;

        color:
          var(--muted);

        font-size: 8px;
        font-weight: 800;

        letter-spacing:
          0.08em;
      }


      .approval-version strong {
        display: block;

        margin-top:
          3px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        color:
          var(--brand);

        font-size: 18px;
      }


      .approval-status-row {
        display: flex;

        justify-content:
          space-between;

        align-items:
          center;

        gap: 15px;

        margin-bottom:
          18px;

        padding:
          10px 12px;

        border-radius:
          10px;

        background:
          #f7f3f0;
      }


      .approval-valid {
        display:
          inline-flex;

        align-items:
          center;

        gap: 6px;

        color:
          var(--success);

        font-size: 10px;

        font-weight: 750;
      }


      .approval-status-row
        > span {
        color:
          var(--muted);

        font-size: 9px;
      }


      .approval-items {
        display: grid;

        gap: 12px;
      }


      .approval-item {
        display: grid;

        grid-template-columns:
          92px
          minmax(0, 1fr)
          auto;

        gap: 16px;

        align-items:
          center;

        padding: 15px;

        border:
          1px solid
          #eadbd8;

        border-radius:
          16px;

        background:
          #fffdfb;

        transition:
          transform 160ms ease,
          box-shadow 160ms ease,
          border-color 160ms ease;
      }


      .approval-item:hover {
        transform:
          translateY(-2px);

        border-color:
          #d9bcc3;

        box-shadow:
          0 12px 30px
          rgba(
            67,
            17,
            31,
            0.06
          );
      }


      .approval-item-image {
        width: 92px;
        height: 92px;

        overflow: hidden;

        border-radius:
          14px;

        background:
          #f8f1ee;
      }


      .approval-item-main {
        min-width: 0;
      }


      .approval-item-top {
        display: flex;

        justify-content:
          space-between;

        gap: 10px;

        align-items:
          center;
      }


      .approval-item-top
        > span {
        color:
          var(--brand);

        font-size: 9px;
        font-weight: 800;

        letter-spacing:
          0.1em;
      }


      .approval-item-top
        small {
        color:
          var(--muted);

        font-size: 9px;
      }


      .approval-item-main h3 {
        margin:
          5px 0 7px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        font-size: 20px;

        font-weight: 500;

        line-height: 1.25;

        color:
          #43111f;
      }


      .approval-item-meta {
        display: flex;

        flex-wrap: wrap;

        gap: 6px;
      }


      .approval-item-meta
        span {
        padding:
          4px 7px;

        border:
          1px solid
          #eadbd8;

        border-radius:
          999px;

        background:
          #faf5f2;

        color:
          #765a61;

        font-size: 8px;

        text-transform:
          capitalize;
      }


      .approval-item-price {
        min-width:
          105px;

        text-align:
          right;
      }


      .approval-item-price
        > span {
        display: block;

        color:
          var(--muted);

        font-size: 8px;
        font-weight: 800;

        letter-spacing:
          0.08em;
      }


      .approval-item-price
        strong {
        display: block;

        margin-top:
          5px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        font-size: 19px;

        font-weight: 500;

        color:
          #43111f;
      }


      .approval-context {
        padding: 22px;
      }


      .approval-context-head {
        display: flex;

        gap: 11px;

        align-items:
          center;
      }


      .approval-context-icon {
        width: 36px;
        height: 36px;

        flex-shrink: 0;

        display: grid;

        place-items:
          center;

        border-radius:
          10px;

        background:
          var(--brand-soft);

        color:
          var(--brand);
      }


      .approval-context-head
        span {
        color:
          var(--brand);

        font-size: 8px;
        font-weight: 800;

        letter-spacing:
          0.1em;
      }


      .approval-context-head
        h3 {
        margin:
          3px 0 0;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        font-size: 19px;
        font-weight: 500;

        color:
          #43111f;
      }


      .approval-context
        > p {
        margin:
          14px 0 0;

        color:
          var(--muted);

        font-size: 11px;

        line-height: 1.6;

        text-transform:
          capitalize;
      }


      .approval-context-tags {
        display: flex;

        flex-wrap: wrap;

        gap: 6px;

        margin-top:
          10px;
      }


      .approval-context-tags
        span {
        padding:
          5px 8px;

        border-radius:
          999px;

        background:
          #f7eaed;

        color:
          var(--brand);

        font-size: 8px;

        text-transform:
          capitalize;
      }


      .approval-policy-note {
        display: flex;

        gap: 8px;

        margin-top:
          15px;

        padding: 11px;

        border:
          1px solid
          #eadbd8;

        border-radius:
          10px;

        background:
          #faf6f3;

        color:
          var(--brand);
      }


      .approval-policy-note
        > svg {
        flex-shrink: 0;

        margin-top: 1px;
      }


      .approval-policy-note
        p {
        margin: 0;

        color:
          var(--muted);

        font-size: 9px;

        line-height: 1.5;
      }


      .approval-summary-column {
        position: sticky;

        top: 92px;
      }


      .approval-summary {
        padding: 23px;

        box-shadow:
          0 18px 50px
          rgba(
            66,
            32,
            40,
            0.07
          );
      }


      .approval-summary-head {
        display: flex;

        justify-content:
          space-between;

        align-items:
          center;

        gap: 15px;

        margin-bottom:
          15px;

        color:
          var(--brand);
      }


      .approval-summary-head
        span {
        display: block;

        color:
          var(--muted);

        font-size: 8px;
        font-weight: 800;

        letter-spacing:
          0.1em;
      }


      .approval-summary-head
        h2 {
        margin:
          4px 0 0;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        font-size: 22px;
        font-weight: 500;

        color:
          #43111f;
      }


      .approval-summary-row {
        display: flex;

        justify-content:
          space-between;

        align-items:
          center;

        gap: 15px;

        padding:
          11px 0;

        border-bottom:
          1px solid
          #eee1de;

        font-size: 11px;
      }


      .approval-summary-row
        span {
        color:
          var(--muted);
      }


      .approval-summary-row
        strong {
        color:
          #4d3038;
      }


      .approval-remaining {
        color:
          var(--success) !important;
      }


      .approval-total {
        margin-top:
          18px;

        padding:
          16px;

        border:
          1px solid
          #e6d4d8;

        border-radius:
          12px;

        background:
          linear-gradient(
            145deg,
            #fff8f9,
            #f8edef
          );
      }


      .approval-total
        > span {
        display: block;

        color:
          var(--muted);

        font-size: 9px;
      }


      .approval-total
        strong {
        display: block;

        margin-top:
          5px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        font-size: 31px;

        font-weight: 500;

        color:
          var(--brand);
      }


      .approval-total
        small {
        display: block;

        margin-top:
          5px;

        color:
          var(--muted);

        font-size: 8px;

        line-height: 1.45;
      }


      .approval-security {
        display: flex;

        gap: 9px;

        margin-top:
          14px;

        padding: 12px;

        border-radius:
          11px;

        background:
          #f7f2ef;

        color:
          var(--brand);
      }


      .approval-security
        > svg {
        flex-shrink: 0;

        margin-top: 1px;
      }


      .approval-security
        strong {
        display: block;

        font-size: 9px;
      }


      .approval-security p {
        margin:
          3px 0 0;

        color:
          var(--muted);

        font-size: 8px;

        line-height: 1.5;
      }


      .approval-error {
        margin-top: 14px;

        padding: 11px;

        border:
          1px solid
          #e9c4cb;

        border-radius:
          9px;

        background:
          #fff1f3;

        color:
          #8b1e31;

        font-size: 10px;
      }


      .approval-submit {
        width: 100%;

        min-height: 49px;

        margin-top:
          16px;

        padding:
          0 15px;

        border: 0;

        border-radius:
          10px;

        display: flex;

        align-items:
          center;

        justify-content:
          center;

        gap: 7px;

        background:
          linear-gradient(
            135deg,
            #701e38,
            #521326
          );

        color: white;

        cursor: pointer;

        font-size: 11px;

        font-weight: 750;

        box-shadow:
          0 10px 24px
          rgba(
            91,
            20,
            42,
            0.17
          );

        transition:
          transform
            150ms ease,
          box-shadow
            150ms ease,
          opacity
            150ms ease;
      }


      .approval-submit:hover:not(
          :disabled
        ) {
        transform:
          translateY(-1px);

        box-shadow:
          0 13px 29px
          rgba(
            91,
            20,
            42,
            0.22
          );
      }


      .approval-submit:disabled {
        cursor:
          not-allowed;

        opacity: 0.62;
      }


      .approval-loader {
        width: 14px;
        height: 14px;

        border:
          2px solid
          rgba(
            255,
            255,
            255,
            0.35
          );

        border-top-color:
          white;

        border-radius:
          999px;

        animation:
          approval-spin
          0.8s linear
          infinite;
      }


      .approval-consent-copy {
        margin:
          10px 4px 0;

        text-align:
          center;

        color:
          var(--muted);

        font-size: 8px;

        line-height: 1.5;
      }


      @keyframes approval-spin {
        to {
          transform:
            rotate(360deg);
        }
      }


      .approval-empty {
        min-height:
          calc(
            100vh - 70px
          );

        display: grid;

        place-items:
          center;

        padding: 30px;

        background:
          #fbf6f3;
      }


      .approval-empty-card {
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

        text-align:
          center;

        box-shadow:
          0 20px 60px
          rgba(
            70,
            34,
            43,
            0.07
          );
      }


      .approval-empty-icon {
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


      .approval-empty-card
        > span {
        color:
          var(--brand);

        font-size: 9px;

        font-weight: 800;

        letter-spacing:
          0.1em;
      }


      .approval-empty-card
        h1 {
        margin:
          10px 0 9px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        color:
          #43111f;
      }


      .approval-empty-card
        p {
        max-width:
          380px;

        margin:
          0 auto;

        color:
          var(--muted);

        font-size: 12px;

        line-height: 1.6;
      }


      .approval-empty-card
        button {
        min-height: 45px;

        margin-top:
          20px;

        padding:
          0 16px;

        border: 0;

        border-radius:
          10px;

        display:
          inline-flex;

        align-items:
          center;

        gap: 7px;

        background:
          var(--brand);

        color: white;

        cursor: pointer;

        font-weight: 700;
      }


      @media (
        max-width: 900px
      ) {
        .approval-grid {
          grid-template-columns:
            minmax(0, 1fr)
            300px;
        }
      }


      @media (
        max-width: 760px
      ) {
        .approval-page {
          padding:
            30px 0 120px;
        }

        .approval-grid {
          grid-template-columns:
            1fr;
        }

        .approval-summary-column {
          position: static;
        }
      }


      @media (
        max-width: 600px
      ) {
        .approval-heading {
          margin:
            28px 0 32px;
        }

        .approval-heading h1 {
          font-size: 40px;
        }

        .approval-cart-card,
        .approval-summary,
        .approval-context {
          padding: 17px;
        }

        .approval-cart-header {
          flex-direction:
            column;
        }

        .approval-version {
          display: flex;

          align-items:
            baseline;

          gap: 5px;

          min-width: 0;

          text-align: left;
        }

        .approval-item {
          grid-template-columns:
            84px
            minmax(0, 1fr);
        }

        .approval-item-image {
          width: 84px;
          height: 84px;
        }

        .approval-item-price {
          grid-column: 2;

          min-width: 0;

          text-align: left;
        }

        .approval-item-price
          strong {
          font-size: 17px;
        }

        .approval-submit {
          position: fixed;

          left: 12px;
          bottom: 12px;

          z-index: 45;

          width:
            calc(
              100% - 24px
            );

          margin: 0;

          box-shadow:
            0 10px 35px
            rgba(
              64,
              15,
              29,
              0.25
            );
        }
      }
    `}</style>
  );
}