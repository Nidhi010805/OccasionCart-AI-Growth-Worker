"use client";

import {
  useEffect,
  useState,
} from "react";

import {
  useRouter,
} from "next/navigation";

import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  LoaderCircle,
  RefreshCcw,
  ShieldAlert,
  Sparkles,
  TriangleAlert,
} from "lucide-react";

import {
  ProductImage,
} from "@/components/products/product-image";

import {
  applyRecovery,
  getRecoveryPlan,
} from "@/lib/api/checkout";

import type {
  RecoveryCandidate,
  RecoveryPlan,
} from "@/lib/types/checkout";

import {
  formatINR,
} from "@/lib/utils/currency";

import {
  useShoppingStore,
} from "@/store/shopping-store";


export default function RecoveryPage() {
  const router = useRouter();

  const {
    cart,
    setCart,
  } = useShoppingStore();

  const [
    recovery,
    setRecovery,
  ] =
    useState<RecoveryPlan | null>(
      null
    );

  const [
    isLoading,
    setIsLoading,
  ] = useState(true);

  const [
    applyingId,
    setApplyingId,
  ] =
    useState<string | null>(
      null
    );

  const [
    error,
    setError,
  ] =
    useState<string | null>(
      null
    );


  useEffect(() => {
    if (!cart) {
      return;
    }

    const cartId =
      cart.cart_id;

    async function loadRecovery() {
      try {
        const result =
          await getRecoveryPlan(
            cartId
          );

        setRecovery(result);
        setError(null);
      } catch (
        requestError
      ) {
        setError(
          requestError instanceof Error
            ? requestError.message
            : "Unable to load recovery options."
        );
      } finally {
        setIsLoading(false);
      }
    }

    void loadRecovery();
  }, [cart]);


  if (!cart) {
    return (
      <main className="recovery-empty">
        <div className="recovery-empty-card">
          <div className="recovery-empty-icon">
            <ShieldAlert
              size={22}
            />
          </div>

          <span>
            NO CART TO RECOVER
          </span>

          <h1>
            Nothing needs recovery yet.
          </h1>

          <p>
            Start a shopping session
            and build a cart first.
          </p>

          <button
            className="oc-button-primary"
            onClick={() =>
              router.push("/shop")
            }
          >
            Start Shopping
          </button>
        </div>

        <RecoveryStyles />
      </main>
    );
  }


  async function handleReplace(
    candidate:
      RecoveryCandidate
  ) {
    if (
      !cart ||
      !recovery?.issues.length
    ) {
      return;
    }

    const issue =
      recovery.issues[0];

    setApplyingId(
      candidate.product_id
    );

    setError(null);

    try {
      const updated =
        await applyRecovery(
          cart.cart_id,
          issue.affected_product_id,
          candidate.product_id
        );

      const nextItems =
        cart.items.map(
          (item) => {
            if (
              item.product_id !==
              issue.affected_product_id
            ) {
              return item;
            }

            return {
              ...item,

              product_id:
                candidate.product_id,

              sku:
                candidate.sku,

              name:
                candidate.name,

              category:
                candidate.category,

              unit_price_paise:
                candidate.price_paise,

              line_total_paise:
                candidate.price_paise *
                item.quantity,

              primary_color:
                candidate.primary_color ?? null,

              image_url:
                candidate.image_url ?? null,
            };
          }
        );

      setCart({
        ...cart,

        cart_version:
          updated.cart_version,

        total_paise:
          updated.total_paise,

        budget_paise:
          updated.budget_paise,

        remaining_paise:
          updated.remaining_paise,

        within_budget:
          updated.remaining_paise >=
          0,

        items: nextItems,
      });

      router.push(
        "/shop/approval"
      );
    } catch (
      requestError
    ) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "Unable to apply replacement."
      );
    } finally {
      setApplyingId(null);
    }
  }


  if (isLoading) {
    return (
      <main className="recovery-loading">
        <div className="recovery-loading-icon">
          <LoaderCircle
            className="recovery-spin"
            size={25}
          />
        </div>

        <span>
          SAFE RECOVERY
        </span>

        <strong>
          Finding safe alternatives...
        </strong>

        <p>
          Checking active catalog
          products against your
          budget and current cart.
        </p>

        <RecoveryStyles />
      </main>
    );
  }


  return (
    <main className="recovery-page">
      <div className="recovery-glow recovery-glow-left" />
      <div className="recovery-glow recovery-glow-right" />

      <div className="oc-container recovery-container">
        <button
          className="recovery-back"
          onClick={() =>
            router.push(
              "/shop/checkout"
            )
          }
        >
          <ArrowLeft
            size={15}
          />

          Back to checkout
        </button>


        <header className="recovery-heading">
          <div className="recovery-eyebrow">
            <ShieldAlert
              size={13}
            />

            SAFE CART RECOVERY
          </div>

          <h1>
            Your look needs
            <span>
              a small update.
            </span>
          </h1>

          <p>
            Something changed after
            your cart was prepared.
            OccasionCart will never
            silently substitute a
            product or charge you a
            changed amount.
          </p>

          <div className="recovery-heading-meta">
            <span>
              <ShieldAlert
                size={12}
              />
              No silent replacement
            </span>

            <span>
              <RefreshCcw
                size={12}
              />
              Fresh cart version
            </span>

            <span>
              <CheckCircle2
                size={12}
              />
              New approval required
            </span>
          </div>
        </header>


        {error && (
          <div className="recovery-error">
            <div className="recovery-error-icon">
              <TriangleAlert
                size={18}
              />
            </div>

            <div>
              <strong>
                Recovery needs attention
              </strong>

              <p>
                {error}
              </p>
            </div>
          </div>
        )}


        {!recovery?.recovery_required ? (
          <div className="recovery-no-issue">
            <div className="recovery-success-icon">
              <CheckCircle2
                size={24}
              />
            </div>

            <div>
              <span>
                CART HEALTHY
              </span>

              <h2>
                No recovery is required
              </h2>

              <p>
                Your cart currently
                has no stock or price
                issue.
              </p>
            </div>

            <button
              className="oc-button-primary"
              onClick={() =>
                router.push(
                  "/shop/checkout"
                )
              }
            >
              Return to Checkout

              <ArrowRight
                size={14}
              />
            </button>
          </div>
        ) : (
          <div className="recovery-grid">
            <section className="recovery-main">
              <div className="recovery-problem">
                <div className="recovery-problem-head">
                  <div>
                    <span>
                      WHAT CHANGED
                    </span>

                    <h2>
                      Cart update detected
                    </h2>
                  </div>

                  <div className="recovery-problem-icon">
                    <TriangleAlert
                      size={18}
                    />
                  </div>
                </div>

                <div className="recovery-issues">
                  {recovery.issues.map(
                    (issue) => (
                      <div
                        key={`${issue.code}-${issue.affected_product_id}`}
                        className="recovery-issue"
                      >
                        <div className="recovery-issue-marker">
                          <TriangleAlert
                            size={16}
                          />
                        </div>

                        <div>
                          <strong>
                            {issue.code ===
                            "PRODUCT_OUT_OF_STOCK"
                              ? "Product unavailable"
                              : issue.code ===
                                  "PRICE_CHANGED"
                                ? "Price changed"
                                : "Cart item changed"}
                          </strong>

                          <p>
                            {
                              issue.message
                            }
                          </p>

                          {issue.old_price_paise !=
                            null &&
                            issue.current_price_paise !=
                              null && (
                              <div className="recovery-price-change">
                                <span>
                                  Previous
                                </span>

                                <strong>
                                  {formatINR(
                                    issue.old_price_paise
                                  )}
                                </strong>

                                <ArrowRight
                                  size={12}
                                />

                                <span>
                                  Current
                                </span>

                                <strong>
                                  {formatINR(
                                    issue.current_price_paise
                                  )}
                                </strong>
                              </div>
                            )}
                        </div>
                      </div>
                    )
                  )}
                </div>
              </div>


              <div className="recovery-title-row">
                <div>
                  <span>
                    SAFE ALTERNATIVES
                  </span>

                  <h2>
                    Choose a replacement
                  </h2>

                  <p>
                    Every option below
                    comes from the active
                    merchant catalog.
                  </p>
                </div>

                <div className="recovery-sparkle">
                  <Sparkles
                    size={18}
                  />
                </div>
              </div>


              <div className="recovery-candidates">
                {recovery.candidates.length ===
                0 ? (
                  <div className="recovery-none">
                    <div>
                      <TriangleAlert
                        size={20}
                      />
                    </div>

                    <strong>
                      No safe replacement
                      available
                    </strong>

                    <p>
                      There is currently
                      no suitable catalog
                      replacement within
                      your budget.
                    </p>
                  </div>
                ) : (
                  recovery.candidates.map(
                    (
                      candidate
                    ) => (
                      <CandidateCard
                        key={
                          candidate.product_id
                        }
                        candidate={
                          candidate
                        }
                        applying={
                          applyingId ===
                          candidate.product_id
                        }
                        onApply={() =>
                          handleReplace(
                            candidate
                          )
                        }
                      />
                    )
                  )
                )}
              </div>
            </section>


            <aside className="recovery-summary-wrap">
              <div className="recovery-summary">
                <div className="recovery-summary-head">
                  <div>
                    <span>
                      CURRENT CART
                    </span>

                    <h2>
                      Before recovery
                    </h2>
                  </div>

                  <RefreshCcw
                    size={18}
                  />
                </div>

                <div className="recovery-summary-row">
                  <span>
                    Version
                  </span>

                  <strong>
                    #{cart.cart_version}
                  </strong>
                </div>

                <div className="recovery-summary-row">
                  <span>
                    Current total
                  </span>

                  <strong>
                    {formatINR(
                      cart.total_paise
                    )}
                  </strong>
                </div>

                <div className="recovery-summary-row">
                  <span>
                    Budget
                  </span>

                  <strong>
                    {formatINR(
                      cart.budget_paise
                    )}
                  </strong>
                </div>

                <div className="recovery-summary-row">
                  <span>
                    Remaining
                  </span>

                  <strong
                    className={
                      cart.remaining_paise >=
                      0
                        ? "recovery-summary-positive"
                        : "recovery-summary-negative"
                    }
                  >
                    {formatINR(
                      cart.remaining_paise
                    )}
                  </strong>
                </div>


                <div className="recovery-consent">
                  <div className="recovery-consent-icon">
                    <RefreshCcw
                      size={16}
                    />
                  </div>

                  <div>
                    <strong>
                      Fresh approval required
                    </strong>

                    <p>
                      Any replacement
                      creates a new cart
                      version. Your
                      previous approval
                      will no longer
                      authorize it.
                    </p>
                  </div>
                </div>


                <div className="recovery-policy">
                  <ShieldAlert
                    size={14}
                  />

                  <span>
                    Recovery never
                    charges automatically.
                  </span>
                </div>
              </div>
            </aside>
          </div>
        )}
      </div>

      <RecoveryStyles />
    </main>
  );
}


function CandidateCard({
  candidate,
  applying,
  onApply,
}: {
  candidate:
    RecoveryCandidate;
  applying: boolean;
  onApply: () => void;
}) {
  return (
    <article className="recovery-candidate">
      <div className="recovery-product-image">
        <ProductImage
          imageUrl={
            candidate.image_url
          }
          name={
            candidate.name
          }
          category={
            candidate.category
          }
          size="lg"
        />
      </div>

      <div className="recovery-product-content">
        <div className="recovery-product-top">
          <span className="recovery-category">
            {candidate.category}
          </span>

          <span
            className={
              candidate.within_budget
                ? "recovery-budget-ok"
                : "recovery-budget-bad"
            }
          >
            {candidate.within_budget
              ? "✓ Within budget"
              : "Over budget"}
          </span>
        </div>

        <h3>
          {candidate.name}
        </h3>

        <div className="recovery-meta">
          <span>
            {candidate.sku}
          </span>

          {candidate.primary_color && (
            <>
              <span className="recovery-meta-dot">
                •
              </span>

              <span>
                {
                  candidate.primary_color
                }
              </span>
            </>
          )}
        </div>

        <div className="recovery-product-numbers">
          <div>
            <small>
              PRODUCT PRICE
            </small>

            <strong>
              {formatINR(
                candidate.price_paise
              )}
            </strong>
          </div>

          <div>
            <small>
              NEW CART TOTAL
            </small>

            <strong>
              {formatINR(
                candidate.projected_cart_total_paise
              )}
            </strong>
          </div>

          <div>
            <small>
              BUDGET LEFT
            </small>

            <strong
              className={
                candidate.projected_remaining_paise >=
                0
                  ? "recovery-positive"
                  : "recovery-negative"
              }
            >
              {formatINR(
                candidate.projected_remaining_paise
              )}
            </strong>
          </div>
        </div>
      </div>

      <div className="recovery-product-action">
        <button
          type="button"
          className="recovery-use-button"
          onClick={onApply}
          disabled={
            applying ||
            !candidate.within_budget
          }
        >
          {applying ? (
            <>
              <LoaderCircle
                size={14}
                className="recovery-spin"
              />

              Applying...
            </>
          ) : (
            <>
              Use replacement

              <ArrowRight
                size={14}
              />
            </>
          )}
        </button>
      </div>
    </article>
  );
}


function RecoveryStyles() {
  return (
    <style jsx global>{`
      .recovery-page {
        position: relative;
        isolation: isolate;

        min-height: 100vh;

        overflow: hidden;

        padding:
          42px 0 105px;

        background:
          linear-gradient(
            180deg,
            #fffdfb 0%,
            #faf5f2 55%,
            #fffdfb 100%
          );
      }


      .recovery-glow {
        position: absolute;

        z-index: -1;

        border-radius:
          999px;

        filter:
          blur(100px);

        pointer-events: none;
      }


      .recovery-glow-left {
        width: 350px;
        height: 350px;

        top: 210px;
        left: -190px;

        background:
          rgba(
            165,
            70,
            60,
            0.06
          );
      }


      .recovery-glow-right {
        width: 320px;
        height: 320px;

        top: 560px;
        right: -170px;

        background:
          rgba(
            91,
            15,
            34,
            0.07
          );
      }


      .recovery-container {
        max-width: 1180px;
      }


      .recovery-back {
        padding: 0;

        border: 0;

        display: inline-flex;

        align-items: center;

        gap: 7px;

        background:
          transparent;

        color:
          var(--muted);

        cursor: pointer;

        font-size: 11px;

        font-weight: 650;
      }


      .recovery-back:hover {
        color:
          var(--brand);
      }


      .recovery-heading {
        max-width: 790px;

        margin:
          34px 0 40px;
      }


      .recovery-eyebrow {
        width: fit-content;

        display: inline-flex;

        align-items: center;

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


      .recovery-heading h1 {
        margin:
          16px 0 11px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        font-size:
          clamp(
            45px,
            5vw,
            60px
          );

        font-weight: 500;

        line-height: 1;

        letter-spacing:
          -0.045em;

        color:
          #43111f;
      }


      .recovery-heading h1 span {
        display: block;

        margin-top: 6px;

        color:
          #87515f;
      }


      .recovery-heading > p {
        max-width: 650px;

        margin: 0;

        color:
          var(--muted);

        font-size: 13px;

        line-height: 1.7;
      }


      .recovery-heading-meta {
        display: flex;

        flex-wrap: wrap;

        gap: 14px;

        margin-top: 16px;
      }


      .recovery-heading-meta span {
        display: inline-flex;

        align-items: center;

        gap: 5px;

        color:
          #775f65;

        font-size: 9px;
      }


      .recovery-grid {
        display: grid;

        grid-template-columns:
          minmax(0, 1fr)
          325px;

        gap: 26px;

        align-items: start;
      }


      .recovery-main {
        min-width: 0;

        display: grid;

        gap: 23px;
      }


      .recovery-problem,
      .recovery-summary,
      .recovery-candidate,
      .recovery-no-issue,
      .recovery-none {
        border:
          1px solid
          #e8dcda;

        border-radius:
          17px;

        background:
          rgba(
            255,
            253,
            251,
            0.93
          );

        box-shadow:
          0 13px 38px
          rgba(
            70,
            33,
            42,
            0.045
          );
      }


      .recovery-problem {
        padding: 22px;
      }


      .recovery-problem-head {
        display: flex;

        align-items:
          flex-start;

        justify-content:
          space-between;

        gap: 16px;

        padding-bottom:
          13px;

        border-bottom:
          1px solid
          #eee2df;
      }


      .recovery-problem-head span,
      .recovery-title-row
        > div:first-child
        > span,
      .recovery-summary-head span {
        display: block;

        color:
          var(--brand);

        font-size: 8px;

        font-weight: 850;

        letter-spacing:
          0.11em;
      }


      .recovery-problem-head h2,
      .recovery-title-row h2,
      .recovery-summary-head h2 {
        margin:
          4px 0 0;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        color:
          #43111f;

        font-size: 23px;

        font-weight: 500;
      }


      .recovery-problem-icon {
        width: 38px;
        height: 38px;

        flex-shrink: 0;

        display: grid;

        place-items: center;

        border-radius:
          10px;

        background:
          #f9e9e6;

        color:
          #a3453d;
      }


      .recovery-issues {
        display: grid;
      }


      .recovery-issue {
        display: flex;

        gap: 11px;

        padding:
          16px 0 4px;
      }


      .recovery-issue-marker {
        width: 32px;
        height: 32px;

        flex-shrink: 0;

        display: grid;

        place-items: center;

        border-radius:
          9px;

        background:
          #f8e7e4;

        color:
          #a3443c;
      }


      .recovery-issue strong {
        color:
          #6f292d;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        font-size: 15px;

        font-weight: 500;
      }


      .recovery-issue p {
        margin:
          4px 0 0;

        color:
          var(--muted);

        font-size: 9px;

        line-height: 1.6;
      }


      .recovery-price-change {
        width: fit-content;

        display: flex;

        align-items: center;

        flex-wrap: wrap;

        gap: 6px;

        margin-top: 9px;

        padding:
          7px 9px;

        border-radius:
          8px;

        background:
          #faf4f2;

        font-size: 8px;
      }


      .recovery-price-change span {
        color:
          var(--muted);
      }


      .recovery-price-change strong {
        color:
          #71323b;

        font-family: inherit;

        font-size: 9px;

        font-weight: 700;
      }


      .recovery-title-row {
        display: flex;

        align-items:
          flex-start;

        justify-content:
          space-between;

        gap: 18px;

        margin:
          1px 3px -6px;
      }


      .recovery-title-row h2 {
        font-size: 27px;
      }


      .recovery-title-row p {
        margin:
          5px 0 0;

        color:
          var(--muted);

        font-size: 9px;
      }


      .recovery-sparkle {
        width: 37px;
        height: 37px;

        display: grid;

        place-items: center;

        border-radius:
          10px;

        background:
          var(--brand-soft);

        color:
          var(--brand);
      }


      .recovery-candidates {
        display: grid;

        gap: 13px;
      }


      .recovery-candidate {
        display: grid;

        grid-template-columns:
          110px
          minmax(0, 1fr)
          auto;

        gap: 17px;

        align-items: center;

        padding: 14px;

        transition:
          transform 160ms ease,
          box-shadow 160ms ease,
          border-color 160ms ease;
      }


      .recovery-candidate:hover {
        transform:
          translateY(-2px);

        border-color:
          #dbc7c3;

        box-shadow:
          0 14px 32px
          rgba(
            73,
            37,
            45,
            0.075
          );
      }


      .recovery-product-image {
        width: 110px;
        height: 110px;

        overflow: hidden;

        border-radius:
          14px;
      }


      .recovery-product-content {
        min-width: 0;
      }


      .recovery-product-top {
        display: flex;

        align-items: center;

        justify-content:
          space-between;

        gap: 10px;
      }


      .recovery-category {
        color:
          var(--brand);

        font-size: 8px;

        font-weight: 850;

        letter-spacing:
          0.1em;
      }


      .recovery-product-content h3 {
        margin:
          5px 0 4px;

        color:
          #421522;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        font-size: 20px;

        font-weight: 500;

        line-height: 1.2;
      }


      .recovery-meta {
        display: flex;

        align-items: center;

        flex-wrap: wrap;

        gap: 5px;

        color:
          var(--muted);

        font-size: 8px;

        text-transform:
          capitalize;
      }


      .recovery-meta-dot {
        opacity: 0.55;
      }


      .recovery-product-numbers {
        display: flex;

        flex-wrap: wrap;

        gap: 24px;

        margin-top: 13px;
      }


      .recovery-product-numbers
        > div {
        display: grid;

        gap: 3px;
      }


      .recovery-product-numbers small {
        color:
          #958589;

        font-size: 7px;

        font-weight: 800;

        letter-spacing:
          0.07em;
      }


      .recovery-product-numbers strong {
        color:
          #493137;

        font-size: 11px;

        font-weight: 750;
      }


      .recovery-positive {
        color:
          var(--success) !important;
      }


      .recovery-negative {
        color:
          #a23e3e !important;
      }


      .recovery-product-action {
        min-width: 145px;
      }


      .recovery-use-button {
        width: 100%;

        min-height: 40px;

        display: inline-flex;

        align-items: center;

        justify-content: center;

        gap: 6px;

        padding:
          0 12px;

        border: 0;

        border-radius:
          9px;

        background:
          linear-gradient(
            135deg,
            #65152b,
            #4e0c1e
          );

        color: white;

        cursor: pointer;

        font-size: 9px;

        font-weight: 750;

        white-space: nowrap;

        box-shadow:
          0 7px 18px
          rgba(
            91,
            15,
            34,
            0.14
          );

        transition:
          transform 150ms ease,
          box-shadow 150ms ease,
          opacity 150ms ease;
      }


      .recovery-use-button:hover:not(
          :disabled
        ) {
        transform:
          translateY(-1px);

        box-shadow:
          0 10px 22px
          rgba(
            91,
            15,
            34,
            0.2
          );
      }


      .recovery-use-button:disabled {
        opacity: 0.45;

        cursor:
          not-allowed;

        box-shadow: none;
      }


      .recovery-budget-ok,
      .recovery-budget-bad {
        flex-shrink: 0;

        padding:
          4px 7px;

        border-radius:
          999px;

        font-size: 7px;

        font-weight: 800;

        white-space: nowrap;
      }


      .recovery-budget-ok {
        background:
          #e7f5eb;

        color:
          var(--success);
      }


      .recovery-budget-bad {
        background:
          #f8e6e6;

        color:
          #a23e3e;
      }


      .recovery-summary-wrap {
        position: sticky;

        top: 92px;
      }


      .recovery-summary {
        padding: 21px;
      }


      .recovery-summary-head {
        display: flex;

        align-items: center;

        justify-content:
          space-between;

        gap: 15px;

        padding-bottom:
          14px;

        color:
          var(--brand);
      }


      .recovery-summary-head h2 {
        font-size: 21px;
      }


      .recovery-summary-row {
        display: flex;

        justify-content:
          space-between;

        gap: 15px;

        padding:
          11px 0;

        border-bottom:
          1px solid
          #eee1de;

        font-size: 10px;
      }


      .recovery-summary-row span {
        color:
          var(--muted);
      }


      .recovery-summary-row strong {
        color:
          #4d343a;
      }


      .recovery-summary-positive {
        color:
          var(--success) !important;
      }


      .recovery-summary-negative {
        color:
          #a23e3e !important;
      }


      .recovery-consent {
        display: flex;

        gap: 9px;

        margin-top: 16px;

        padding: 12px;

        border:
          1px solid
          #dfcdd2;

        border-radius:
          11px;

        background:
          #f7ecef;
      }


      .recovery-consent-icon {
        width: 31px;
        height: 31px;

        flex-shrink: 0;

        display: grid;

        place-items: center;

        border-radius:
          8px;

        background:
          white;

        color:
          var(--brand);
      }


      .recovery-consent strong {
        display: block;

        color:
          #5a2938;

        font-size: 9px;
      }


      .recovery-consent p {
        margin:
          3px 0 0;

        color:
          var(--muted);

        font-size: 8px;

        line-height: 1.5;
      }


      .recovery-policy {
        display: flex;

        align-items: center;

        gap: 6px;

        margin-top: 12px;

        color:
          #806970;

        font-size: 8px;
      }


      .recovery-policy svg {
        color:
          var(--brand);
      }


      .recovery-error {
        display: flex;

        gap: 10px;

        margin-bottom: 20px;

        padding: 14px;

        border:
          1px solid
          #edcbc5;

        border-radius:
          13px;

        background:
          #fff5f3;
      }


      .recovery-error-icon {
        width: 34px;
        height: 34px;

        flex-shrink: 0;

        display: grid;

        place-items: center;

        border-radius:
          9px;

        background:
          #f8e3e0;

        color:
          #a3443c;
      }


      .recovery-error strong {
        display: block;

        color:
          #712c32;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        font-size: 14px;

        font-weight: 500;
      }


      .recovery-error p {
        margin:
          3px 0 0;

        color:
          var(--muted);

        font-size: 9px;
      }


      .recovery-no-issue {
        max-width: 760px;

        display: grid;

        grid-template-columns:
          auto
          minmax(0, 1fr)
          auto;

        gap: 15px;

        align-items: center;

        padding: 25px;
      }


      .recovery-success-icon {
        width: 44px;
        height: 44px;

        display: grid;

        place-items: center;

        border-radius:
          999px;

        background:
          #e7f5eb;

        color:
          var(--success);
      }


      .recovery-no-issue
        > div:nth-child(2)
        > span {
        color:
          var(--success);

        font-size: 8px;

        font-weight: 850;

        letter-spacing:
          0.1em;
      }


      .recovery-no-issue h2 {
        margin:
          4px 0 3px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        color:
          #43111f;

        font-size: 22px;

        font-weight: 500;
      }


      .recovery-no-issue p {
        margin: 0;

        color:
          var(--muted);

        font-size: 9px;
      }


      .recovery-none {
        padding: 25px;

        text-align: center;
      }


      .recovery-none
        > div {
        width: 42px;
        height: 42px;

        margin:
          0 auto 10px;

        display: grid;

        place-items: center;

        border-radius:
          999px;

        background:
          #f8e7e4;

        color:
          #a3443c;
      }


      .recovery-none strong {
        display: block;

        color:
          #5f3036;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        font-size: 16px;

        font-weight: 500;
      }


      .recovery-none p {
        max-width: 380px;

        margin:
          5px auto 0;

        color:
          var(--muted);

        font-size: 9px;

        line-height: 1.55;
      }


      .recovery-loading,
      .recovery-empty {
        min-height:
          calc(
            100vh - 70px
          );

        display: grid;

        place-items: center;

        align-content: center;

        gap: 10px;

        padding: 30px;

        text-align: center;

        background:
          #faf6f3;
      }


      .recovery-loading-icon,
      .recovery-empty-icon {
        width: 48px;
        height: 48px;

        display: grid;

        place-items: center;

        border-radius:
          999px;

        background:
          var(--brand-soft);

        color:
          var(--brand);
      }


      .recovery-loading > span,
      .recovery-empty-card > span {
        color:
          var(--brand);

        font-size: 8px;

        font-weight: 850;

        letter-spacing:
          0.1em;
      }


      .recovery-loading > strong {
        margin-top: 2px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        color:
          #43111f;

        font-size: 20px;

        font-weight: 500;
      }


      .recovery-loading > p {
        max-width: 360px;

        margin: 0;

        color:
          var(--muted);

        font-size: 9px;

        line-height: 1.55;
      }


      .recovery-empty-card {
        width: 100%;

        max-width: 500px;

        padding:
          40px 32px;

        border:
          1px solid
          #e8d9d6;

        border-radius:
          20px;

        background:
          white;

        box-shadow:
          0 20px 55px
          rgba(
            65,
            31,
            39,
            0.07
          );
      }


      .recovery-empty-icon {
        margin:
          0 auto 12px;
      }


      .recovery-empty-card h1 {
        margin:
          9px 0 8px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        color:
          #43111f;

        font-size: 29px;

        font-weight: 500;
      }


      .recovery-empty-card p {
        max-width: 330px;

        margin:
          0 auto;

        color:
          var(--muted);

        font-size: 10px;
      }


      .recovery-empty-card
        button {
        margin-top: 18px;
      }


      .recovery-spin {
        animation:
          recovery-spin
          0.85s linear
          infinite;
      }


      @keyframes recovery-spin {
        to {
          transform:
            rotate(360deg);
        }
      }


      @media (
        max-width: 920px
      ) {
        .recovery-grid {
          grid-template-columns:
            minmax(0, 1fr)
            280px;
        }

        .recovery-candidate {
          grid-template-columns:
            90px
            minmax(0, 1fr);
        }

        .recovery-product-image {
          width: 90px;
          height: 90px;
        }

        .recovery-product-action {
          grid-column:
            1 / -1;

          min-width: 0;
        }
      }


      @media (
        max-width: 760px
      ) {
        .recovery-page {
          padding:
            30px 0 90px;
        }

        .recovery-grid {
          grid-template-columns:
            1fr;
        }

        .recovery-summary-wrap {
          position: static;
        }
      }


      @media (
        max-width: 540px
      ) {
        .recovery-heading {
          margin:
            28px 0 32px;
        }

        .recovery-heading h1 {
          font-size: 39px;
        }

        .recovery-product-top {
          align-items:
            flex-start;

          flex-direction:
            column;
        }

        .recovery-candidate {
          grid-template-columns:
            75px
            minmax(0, 1fr);

          gap: 12px;

          padding: 12px;
        }

        .recovery-product-image {
          width: 75px;
          height: 75px;
        }

        .recovery-product-content h3 {
          font-size: 17px;
        }

        .recovery-product-numbers {
          grid-column:
            1 / -1;

          gap: 12px;
        }

        .recovery-product-action {
          grid-column:
            1 / -1;
        }

        .recovery-use-button {
          min-height: 43px;
        }

        .recovery-no-issue {
          grid-template-columns:
            1fr;

          text-align: center;
        }

        .recovery-success-icon {
          margin: auto;
        }

        .recovery-no-issue
          button {
          width: 100%;
        }
      }
    `}</style>
  );
}