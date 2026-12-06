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
  CheckCircle2,
  CreditCard,
  LockKeyhole,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

import {
  CheckoutSummary,
} from "@/components/checkout/checkout-summary";

import {
  ValidationStatus,
} from "@/components/checkout/validation-status";

import {
  RazorpayButton,
} from "@/components/checkout/razorpay-button";

import {
  RecoveryCard,
} from "@/components/checkout/recovery-card";

import {
  CartItem,
} from "@/components/cart/cart-item";

import {
  createCheckoutOrder,
  validateCheckout,
} from "@/lib/api/checkout";

import {
  verifyPayment,
} from "@/lib/api/payments";

import type {
  CheckoutValidation,
} from "@/lib/types/checkout";

import type {
  RazorpaySuccessResponse,
} from "@/lib/types/razorpay";

import {
  loadRazorpayScript,
} from "@/lib/utils/razorpay";

import {
  formatINR,
} from "@/lib/utils/currency";

import {
  useShoppingStore,
} from "@/store/shopping-store";


export default function CheckoutPage() {
  const router = useRouter();

  const {
    cart,
    approval,
    setPayment,
  } = useShoppingStore();

  const [
    validation,
    setValidation,
  ] =
    useState<CheckoutValidation | null>(
      null
    );

  const [
    isValidating,
    setIsValidating,
  ] = useState(true);

  const [
    isPaying,
    setIsPaying,
  ] = useState(false);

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

    async function runValidation() {
      setIsValidating(true);

      try {
        const result =
          await validateCheckout(
            cartId
          );

        setValidation(result);
        setError(null);
      } catch (
        requestError
      ) {
        setValidation(null);

        setError(
          requestError instanceof Error
            ? requestError.message
            : "Checkout validation failed."
        );
      } finally {
        setIsValidating(false);
      }
    }

    void runValidation();
  }, [cart]);


  useEffect(() => {
    if (
      isValidating ||
      !validation ||
      validation.valid
    ) {
      return;
    }

    const codes = new Set(
      validation.violations.map(
        (violation) =>
          violation.code
      )
    );

    const shouldOpenRecovery =
      codes.has(
        "PRODUCT_OUT_OF_STOCK"
      ) ||
      codes.has(
        "PRODUCT_INACTIVE"
      ) ||
      codes.has(
        "PRODUCT_NOT_FOUND"
      ) ||
      codes.has(
        "PRICE_CHANGED"
      );

    const shouldRequestApproval =
      codes.has(
        "APPROVAL_REQUIRED"
      ) ||
      codes.has(
        "APPROVAL_VERSION_MISMATCH"
      ) ||
      codes.has(
        "APPROVAL_AMOUNT_MISMATCH"
      ) ||
      codes.has(
        "CART_CHANGED_BEFORE_PAYMENT"
      );

    if (shouldOpenRecovery) {
      router.replace(
        "/shop/recovery"
      );
      return;
    }

    if (shouldRequestApproval) {
      router.replace(
        "/shop/approval"
      );
    }
  }, [
    isValidating,
    validation,
    router,
  ]);


  if (!cart) {
    return (
      <main className="checkout-empty">
        <div className="checkout-empty-card">
          <div className="checkout-empty-icon">
            <LockKeyhole
              size={23}
            />
          </div>

          <span>
            NO CHECKOUT AVAILABLE
          </span>

          <h1>
            Approve your cart
            before checkout.
          </h1>

          <p>
            OccasionCart needs an
            approved cart before it can
            validate and create a
            payment order.
          </p>

          <button
            onClick={() =>
              router.push("/shop")
            }
          >
            Start Shopping
          </button>
        </div>

        <CheckoutPageStyles />
      </main>
    );
  }


  async function handlePayment() {
    if (!cart) {
      return;
    }

    setIsPaying(true);
    setError(null);

    try {
      const loaded =
        await loadRazorpayScript();

      if (!loaded) {
        throw new Error(
          "Unable to load Razorpay checkout."
        );
      }

      const order =
        await createCheckoutOrder(
          cart.cart_id
        );

      const razorpay =
        new window.Razorpay({
          key: order.key_id,

          amount:
            order.amount_paise,

          currency:
            order.currency,

          name:
            "OccasionCart AI",

          description:
            `Cart version ${order.cart_version}`,

          order_id:
            order.razorpay_order_id,

          theme: {
            color: "#5b0f22",
          },

          modal: {
            ondismiss: () => {
              setIsPaying(false);
            },
          },

          handler: async (
            response:
              RazorpaySuccessResponse
          ) => {
            try {
              const verified =
                await verifyPayment(
                  order.local_order_id,
                  response.razorpay_payment_id,
                  response.razorpay_signature
                );

              setPayment(
                verified
              );

              router.push(
                "/shop/success"
              );
            } catch (
              verificationError
            ) {
              setError(
                verificationError instanceof
                  Error
                  ? verificationError.message
                  : "Payment verification failed."
              );

              setIsPaying(false);
            }
          },
        });

      razorpay.open();
    } catch (
      requestError
    ) {
      const message =
        requestError instanceof Error
          ? requestError.message
          : "Unable to start payment.";

      setError(message);
      setIsPaying(false);
    }
  }


  const validationState =
    isValidating
      ? "loading"
      : validation?.valid
        ? "valid"
        : "invalid";


  const violationCodes =
    new Set(
      validation?.violations.map(
        (violation) =>
          violation.code
      ) ?? []
    );


  const requiresFreshApproval =
    violationCodes.has(
      "APPROVAL_REQUIRED"
    ) ||
    violationCodes.has(
      "APPROVAL_VERSION_MISMATCH"
    ) ||
    violationCodes.has(
      "APPROVAL_AMOUNT_MISMATCH"
    ) ||
    violationCodes.has(
      "CART_CHANGED_BEFORE_PAYMENT"
    );


  const requiresRecovery =
    violationCodes.has(
      "PRODUCT_OUT_OF_STOCK"
    ) ||
    violationCodes.has(
      "PRODUCT_INACTIVE"
    ) ||
    violationCodes.has(
      "PRODUCT_NOT_FOUND"
    ) ||
    violationCodes.has(
      "PRICE_CHANGED"
    );


  const validationMessage =
    !validation?.valid
      ? validation
          ?.violations[0]
          ?.message ??
        null
      : null;


  return (
    <main className="checkout-page">
      <div className="checkout-glow checkout-glow-left" />
      <div className="checkout-glow checkout-glow-right" />

      <div className="oc-container checkout-container">
        <button
          className="checkout-back"
          onClick={() =>
            router.push(
              "/shop/approval"
            )
          }
        >
          <ArrowLeft size={15} />
          Back to approval
        </button>


        <header className="checkout-heading">
          <div className="checkout-eyebrow">
            <LockKeyhole
              size={13}
            />

            SECURE CHECKOUT
          </div>

          <h1>
            One final check.
            <span>
              Then you&apos;re ready to pay.
            </span>
          </h1>

          <p>
            Before Razorpay receives an
            order, OccasionCart validates
            your approved cart one more
            time against live backend
            state.
          </p>

          <div className="checkout-heading-meta">
            <span>
              <CheckCircle2
                size={13}
              />
              Stock checked
            </span>

            <span>
              <ShieldCheck
                size={13}
              />
              Approval verified
            </span>

            <span>
              <CreditCard
                size={13}
              />
              Amount locked
            </span>
          </div>
        </header>


        <div className="checkout-layout">
          <section className="checkout-main">

            <div className="checkout-validation-shell">
              <div className="checkout-section-intro">
                <div>
                  <span>
                    BACKEND VALIDATION
                  </span>

                  <h2>
                    Checkout readiness
                  </h2>
                </div>

                <div className="checkout-section-icon">
                  <ShieldCheck
                    size={17}
                  />
                </div>
              </div>

              <ValidationStatus
                state={
                  validationState
                }
              />
            </div>


            {(error ||
              validationMessage) && (
              <RecoveryCard
                title={
                  requiresFreshApproval
                    ? "Fresh approval required"
                    : requiresRecovery
                      ? "Cart changed before payment"
                      : "Checkout needs attention"
                }
                message={
                  error ??
                  validationMessage ??
                  "Checkout validation failed."
                }
              />
            )}


            {!isValidating &&
              !validation?.valid &&
              (
                requiresFreshApproval ||
                requiresRecovery
              ) && (
                <div className="checkout-recovery-action">

                  <button
                    className="oc-button-secondary"
                    onClick={() =>
                      router.push(
                        requiresFreshApproval
                          ? "/shop/approval"
                          : "/shop/recovery"
                      )
                    }
                  >
                    {requiresFreshApproval
                      ? "Review & Approve Again"
                      : "Open Recovery"}
                  </button>

                </div>
              )}


            <div className="checkout-products">
              <div className="checkout-products-head">
                <div>
                  <span>
                    ORDER ITEMS
                  </span>

                  <h2>
                    Final approved cart
                  </h2>

                  <p>
                    These are the exact
                    items included in your
                    current checkout.
                  </p>
                </div>

                <div className="checkout-item-count">
                  <strong>
                    {cart.items.length}
                  </strong>

                  <span>
                    {cart.items.length === 1
                      ? "item"
                      : "items"}
                  </span>
                </div>
              </div>

              <div className="checkout-product-list">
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


            <div className="checkout-trust">
              <div className="checkout-trust-icon">
                <ShieldCheck
                  size={18}
                />
              </div>

              <div>
                <strong>
                  Why validate again?
                </strong>

                <p>
                  Stock, prices, cart
                  version, approval and
                  approved amount are
                  checked again by the
                  backend. Neither the
                  browser nor AI can
                  bypass these rules.
                </p>
              </div>
            </div>

          </section>


          <aside className="checkout-sidebar">

            <div className="checkout-summary-shell">
              <div className="checkout-sidebar-heading">
                <span>
                  ORDER SUMMARY
                </span>

                <h2>
                  Your checkout
                </h2>
              </div>

              <CheckoutSummary
                cart={cart}
              />
            </div>


            <div className="checkout-payment-card">

              <div className="checkout-payment-head">
                <div className="checkout-payment-icon">
                  <LockKeyhole
                    size={18}
                  />
                </div>

                <div>
                  <span>
                    PAYMENT
                  </span>

                  <h3>
                    Secure payment
                  </h3>
                </div>
              </div>


              <div className="checkout-approval-line">
                <span>
                  Approval
                </span>

                <strong
                  className={
                    approval?.status
                      ? "checkout-approved"
                      : ""
                  }
                >
                  {approval?.status ??
                    "Not loaded"}
                </strong>
              </div>


              <div className="checkout-approval-line">
                <span>
                  Approved version
                </span>

                <strong>
                  {approval
                    ? `#${approval.cart_version}`
                    : "—"}
                </strong>
              </div>


              <div className="checkout-payment-total">
                <span>
                  AMOUNT TO PAY
                </span>

                <strong>
                  {formatINR(
                    cart.total_paise
                  )}
                </strong>

                <small>
                  Backend-controlled
                  checkout amount
                </small>
              </div>


              <RazorpayButton
                amount={
                  cart.total_paise
                }
                loading={
                  isPaying
                }
                disabled={
                  isValidating ||
                  !validation?.valid
                }
                onClick={
                  handlePayment
                }
              />


              <div className="checkout-payment-security">
                <LockKeyhole
                  size={12}
                />

                Payment starts only
                after successful backend
                validation.
              </div>


              <p className="checkout-test-note">
                Razorpay Test Mode
              </p>

            </div>


            <div className="checkout-security-note">
              <ShieldCheck
                size={17}
              />

              <div>
                <strong>
                  Protected checkout
                </strong>

                <p>
                  Your approved amount
                  cannot be changed by
                  frontend code before
                  payment.
                </p>
              </div>
            </div>

          </aside>
        </div>
      </div>

      <CheckoutPageStyles />
    </main>
  );
}


function CheckoutPageStyles() {
  return (
    <style jsx global>{`
      .checkout-page {
        position: relative;
        isolation: isolate;
        min-height: 100vh;
        overflow: hidden;
        padding: 42px 0 110px;

        background:
          linear-gradient(
            180deg,
            #fffdfb 0%,
            #faf5f2 55%,
            #fffdfb 100%
          );
      }

      .checkout-glow {
        position: absolute;
        z-index: -1;
        border-radius: 999px;
        filter: blur(100px);
        pointer-events: none;
      }

      .checkout-glow-left {
        width: 360px;
        height: 360px;
        left: -190px;
        top: 250px;

        background:
          rgba(
            112,
            38,
            58,
            0.07
          );
      }

      .checkout-glow-right {
        width: 320px;
        height: 320px;
        right: -170px;
        top: 550px;

        background:
          rgba(
            223,
            178,
            151,
            0.14
          );
      }

      .checkout-container {
        max-width: 1180px;
      }

      .checkout-back {
        padding: 0;
        border: 0;
        display: inline-flex;
        align-items: center;
        gap: 7px;
        background: transparent;
        color: var(--muted);
        cursor: pointer;
        font-size: 12px;
      }

      .checkout-back:hover {
        color: var(--brand);
      }

      .checkout-heading {
        max-width: 700px;
        margin-top: 28px;
      }

      .checkout-eyebrow {
        display: inline-flex;
        align-items: center;
        gap: 7px;
        color: var(--brand);
        font-size: 10px;
        font-weight: 900;
        letter-spacing: 0.11em;
      }

      .checkout-heading h1 {
        margin: 13px 0 0;
        color: #541023;
        font-family:
          Georgia,
          "Times New Roman",
          serif;
        font-size:
          clamp(
            38px,
            5vw,
            54px
          );
        font-weight: 400;
        line-height: 1.08;
        letter-spacing: -0.04em;
      }

      .checkout-heading h1 span {
        display: block;
        color: #9b6b77;
      }

      .checkout-heading > p {
        max-width: 620px;
        margin: 15px 0 0;
        color: var(--muted);
        font-size: 13px;
        line-height: 1.7;
      }

      .checkout-heading-meta {
        display: flex;
        flex-wrap: wrap;
        gap: 10px;
        margin-top: 18px;
      }

      .checkout-heading-meta span {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 7px 9px;
        border: 1px solid var(--border);
        border-radius: 999px;
        background: rgba(255,255,255,0.75);
        color: var(--muted);
        font-size: 9px;
        font-weight: 700;
      }

      .checkout-layout {
        display: grid;
        grid-template-columns:
          minmax(0, 1fr)
          360px;
        gap: 24px;
        margin-top: 36px;
        align-items: start;
      }

      .checkout-main {
        min-width: 0;
        display: grid;
        gap: 18px;
      }

      .checkout-validation-shell,
      .checkout-products,
      .checkout-trust,
      .checkout-summary-shell,
      .checkout-payment-card,
      .checkout-security-note {
        border: 1px solid var(--border);
        border-radius: 14px;
        background: #fffdfb;
        box-shadow:
          0 10px 28px
          rgba(
            84,
            16,
            35,
            0.035
          );
      }

      .checkout-validation-shell,
      .checkout-products {
        padding: 22px;
      }

      .checkout-section-intro {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        gap: 14px;
        margin-bottom: 18px;
      }

      .checkout-section-intro span,
      .checkout-products-head span,
      .checkout-sidebar-heading span,
      .checkout-payment-head span,
      .checkout-payment-total span {
        color: var(--muted);
        font-size: 9px;
        font-weight: 900;
        letter-spacing: 0.1em;
      }

      .checkout-section-intro h2,
      .checkout-products-head h2,
      .checkout-sidebar-heading h2 {
        margin: 5px 0 0;
        color: #541023;
        font-size: 21px;
      }

      .checkout-section-icon,
      .checkout-trust-icon,
      .checkout-payment-icon {
        width: 36px;
        height: 36px;
        display: grid;
        place-items: center;
        flex-shrink: 0;
        border-radius: 10px;
        background: var(--brand-soft);
        color: var(--brand);
      }

      .checkout-recovery-action {
        display: flex;
        justify-content: flex-start;
      }

      .checkout-products-head {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 18px;
      }

      .checkout-products-head p {
        margin: 7px 0 0;
        color: var(--muted);
        font-size: 11px;
        line-height: 1.55;
      }

      .checkout-item-count {
        min-width: 58px;
        padding: 9px 11px;
        border-radius: 10px;
        background: #f8f0f2;
        text-align: center;
      }

      .checkout-item-count strong,
      .checkout-item-count span {
        display: block;
      }

      .checkout-item-count strong {
        color: var(--brand);
        font-size: 17px;
      }

      .checkout-item-count span {
        margin-top: 2px;
        color: var(--muted);
        font-size: 8px;
        font-weight: 700;
      }

      .checkout-product-list {
        display: grid;
        gap: 12px;
        margin-top: 18px;
      }

      .checkout-trust {
        display: flex;
        gap: 13px;
        padding: 17px;
      }

      .checkout-trust strong,
      .checkout-security-note strong {
        color: #541023;
        font-size: 11px;
      }

      .checkout-trust p,
      .checkout-security-note p {
        margin: 4px 0 0;
        color: var(--muted);
        font-size: 10px;
        line-height: 1.55;
      }

      .checkout-sidebar {
        display: grid;
        gap: 14px;
        position: sticky;
        top: 24px;
      }

      .checkout-summary-shell,
      .checkout-payment-card {
        padding: 20px;
      }

      .checkout-sidebar-heading {
        margin-bottom: 15px;
      }

      .checkout-payment-head {
        display: flex;
        align-items: center;
        gap: 11px;
        margin-bottom: 17px;
      }

      .checkout-payment-head h3 {
        margin: 3px 0 0;
        color: #541023;
        font-size: 15px;
      }

      .checkout-approval-line {
        display: flex;
        justify-content: space-between;
        gap: 15px;
        padding: 10px 0;
        border-top: 1px solid var(--border);
        color: var(--muted);
        font-size: 10px;
      }

      .checkout-approval-line strong {
        color: #541023;
      }

      .checkout-approved {
        color: var(--success) !important;
      }

      .checkout-payment-total {
        margin: 11px 0 16px;
        padding: 15px;
        border-radius: 11px;
        background: #f9f2f4;
      }

      .checkout-payment-total strong {
        display: block;
        margin-top: 6px;
        color: #541023;
        font-family:
          Georgia,
          "Times New Roman",
          serif;
        font-size: 28px;
      }

      .checkout-payment-total small {
        display: block;
        margin-top: 4px;
        color: var(--muted);
        font-size: 9px;
      }

      .checkout-payment-security {
        display: flex;
        align-items: center;
        gap: 6px;
        margin-top: 12px;
        color: var(--muted);
        font-size: 9px;
        line-height: 1.45;
      }

      .checkout-test-note {
        margin: 11px 0 0;
        text-align: center;
        color: var(--gold);
        font-size: 9px;
        font-weight: 800;
      }

      .checkout-security-note {
        display: flex;
        gap: 10px;
        padding: 14px;
        color: var(--brand);
      }

      .checkout-empty {
        min-height: 100vh;
        display: grid;
        place-items: center;
        padding: 24px;
        background: #fbf8f6;
      }

      .checkout-empty-card {
        width: min(100%, 480px);
        padding: 34px;
        border: 1px solid var(--border);
        border-radius: 16px;
        background: white;
        text-align: center;
      }

      .checkout-empty-icon {
        width: 46px;
        height: 46px;
        display: grid;
        place-items: center;
        margin: 0 auto 14px;
        border-radius: 12px;
        background: var(--brand-soft);
        color: var(--brand);
      }

      .checkout-empty-card > span {
        color: var(--muted);
        font-size: 9px;
        font-weight: 900;
        letter-spacing: 0.1em;
      }

      .checkout-empty-card h1 {
        margin: 9px 0 0;
        color: #541023;
        font-family:
          Georgia,
          "Times New Roman",
          serif;
        font-size: 29px;
      }

      .checkout-empty-card p {
        margin: 11px 0 0;
        color: var(--muted);
        font-size: 11px;
        line-height: 1.6;
      }

      .checkout-empty-card button {
        margin-top: 18px;
        min-height: 40px;
        padding: 0 15px;
        border: 0;
        border-radius: 9px;
        background: var(--brand);
        color: white;
        cursor: pointer;
        font-weight: 800;
      }

      @media (
        max-width: 900px
      ) {
        .checkout-layout {
          grid-template-columns: 1fr;
        }

        .checkout-sidebar {
          position: static;
        }
      }

      @media (
        max-width: 600px
      ) {
        .checkout-page {
          padding:
            28px 0 70px;
        }

        .checkout-heading h1 {
          font-size: 34px;
        }

        .checkout-products-head {
          flex-direction: column;
        }

        .checkout-item-count {
          display: flex;
          align-items: center;
          gap: 5px;
        }

        .checkout-item-count span {
          margin-top: 0;
        }
      }
    `}</style>
  );
}