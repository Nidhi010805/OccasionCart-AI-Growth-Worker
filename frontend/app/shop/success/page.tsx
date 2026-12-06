"use client";

import {
  useRouter,
} from "next/navigation";

import {
  ArrowRight,
  Check,
  CheckCircle2,
  LockKeyhole,
  ReceiptText,
  RotateCcw,
  ShieldCheck,
  ShoppingBag,
  Sparkles,
} from "lucide-react";

import {
  formatINR,
} from "@/lib/utils/currency";

import {
  useShoppingStore,
} from "@/store/shopping-store";


export default function SuccessPage() {
  const router = useRouter();

  const {
    cart,
    payment,
    reset,
  } = useShoppingStore();


  if (!payment) {
    return (
      <main className="success-empty">
        <div className="success-empty-card">
          <div className="success-empty-icon">
            <ReceiptText
              size={22}
            />
          </div>

          <span>
            NO COMPLETED PAYMENT
          </span>

          <h1>
            Nothing to show here yet.
          </h1>

          <p>
            A successfully verified
            payment will appear here
            after you complete checkout.
          </p>

          <button
            className="oc-button-primary"
            onClick={() =>
              router.push("/shop")
            }
          >
            <Sparkles size={15} />
            Start Shopping
          </button>
        </div>

        <SuccessStyles />
      </main>
    );
  }


  function shopAgain() {
    reset();

    router.push("/shop");
  }


  return (
    <main className="success-page">
      <div className="success-glow success-glow-left" />
      <div className="success-glow success-glow-right" />

      <div className="success-shell">
        {/* Success hero */}

        <div className="success-icon-wrap">
          <div className="success-icon-ring">
            <div className="success-icon">
              <Check size={31} />
            </div>
          </div>
        </div>


        <div className="success-chip">
          <ShieldCheck
            size={13}
          />

          PAYMENT VERIFIED
        </div>


        <h1>
          Your look is
          <span>
            officially yours.
          </span>
        </h1>


        <p className="success-lead">
          Payment received successfully.
          OccasionCart verified the
          Razorpay payment signature on
          the backend before confirming
          your order.
        </p>


        <div className="success-mini-trust">
          <span>
            <CheckCircle2
              size={12}
            />
            Payment received
          </span>

          <span>
            <ShieldCheck
              size={12}
            />
            Signature verified
          </span>

          <span>
            <LockKeyhole
              size={12}
            />
            Order secured
          </span>
        </div>


        {/* Main receipt */}

        <section className="success-order">
          <div className="success-order-header">
            <div className="success-order-title">
              <div className="success-order-icon">
                <ReceiptText
                  size={18}
                />
              </div>

              <div>
                <span>
                  ORDER CONFIRMATION
                </span>

                <h2>
                  Payment receipt
                </h2>
              </div>
            </div>

            <div className="success-paid-badge">
              <CheckCircle2
                size={12}
              />

              {payment.order_status}
            </div>
          </div>


          <div className="success-amount-section">
            <div>
              <span>
                AMOUNT PAID
              </span>

              <strong>
                {formatINR(
                  payment.amount_paise
                )}
              </strong>

              <small>
                {payment.currency}
                {" "}payment completed
              </small>
            </div>

            <div className="success-payment-mark">
              <Check size={20} />
            </div>
          </div>


          <div className="success-details">
            <SuccessRow
              label="Local order"
              value={
                payment.local_order_id
              }
            />

            <SuccessRow
              label="Razorpay order"
              value={
                payment.razorpay_order_id
              }
            />

            <SuccessRow
              label="Payment ID"
              value={
                payment.razorpay_payment_id
              }
            />

            <SuccessRow
              label="Currency"
              value={
                payment.currency
              }
            />

            {cart && (
              <SuccessRow
                label="Final cart version"
                value={
                  `#${cart.cart_version}`
                }
              />
            )}
          </div>


          <div className="success-security">
            <div className="success-security-icon">
              <LockKeyhole
                size={17}
              />
            </div>

            <div>
              <strong>
                Server-side verified
              </strong>

              <p>
                This order was marked as
                paid only after backend
                verification of the
                Razorpay signature — not
                from the browser callback
                alone.
              </p>
            </div>
          </div>
        </section>


        {/* Progress */}

        <section className="success-progress-card">
          <div className="success-progress-heading">
            <span>
              ORDER JOURNEY
            </span>

            <strong>
              Completed
            </strong>
          </div>

          <div className="success-flow">
            <FlowStep
              label="Cart approved"
            />

            <FlowLine />

            <FlowStep
              label="Validated"
            />

            <FlowLine />

            <FlowStep
              label="Paid"
            />

            <FlowLine />

            <FlowStep
              label="Verified"
            />
          </div>
        </section>


        {/* Next actions */}

        <div className="success-next-heading">
          <ShoppingBag size={15} />

          <span>
            What would you like to do next?
          </span>
        </div>


        <div className="success-next">
          <button
            className="success-primary-action"
            onClick={shopAgain}
          >
            <Sparkles size={16} />

            <span>
              <strong>
                Build Another Look
              </strong>

              <small>
                Start a fresh AI shopping session
              </small>
            </span>

            <ArrowRight
              size={15}
            />
          </button>


          <button
            className="success-secondary-action"
            onClick={() =>
              router.push(
                "/merchant"
              )
            }
          >
            <ShoppingBag
              size={16}
            />

            <span>
              <strong>
                Merchant Dashboard
              </strong>

              <small>
                View commerce activity
              </small>
            </span>

            <ArrowRight
              size={15}
            />
          </button>
        </div>


        <button
          className="success-reset"
          onClick={shopAgain}
        >
          <RotateCcw
            size={12}
          />

          Clear shopping session
        </button>
      </div>

      <SuccessStyles />
    </main>
  );
}


function SuccessRow({
  label,
  value,
}: {
  label: string;
  value: string;
}) {
  return (
    <div className="success-row">
      <span>
        {label}
      </span>

      <strong
        title={value}
      >
        {value}
      </strong>
    </div>
  );
}


function FlowStep({
  label,
}: {
  label: string;
}) {
  return (
    <div className="success-flow-step">
      <span>
        <Check size={12} />
      </span>

      <strong>
        {label}
      </strong>
    </div>
  );
}


function FlowLine() {
  return (
    <div className="success-flow-line">
      <span />
    </div>
  );
}


function SuccessStyles() {
  return (
    <style jsx global>{`
      .success-page {
        position: relative;
        isolation: isolate;

        min-height: 100vh;

        overflow: hidden;

        padding:
          58px 20px 105px;

        background:
          linear-gradient(
            180deg,
            #fffdfb 0%,
            #faf6f2 55%,
            #fffdfb 100%
          );
      }


      .success-glow {
        position: absolute;
        z-index: -1;

        border-radius: 999px;

        filter: blur(100px);

        pointer-events: none;
      }


      .success-glow-left {
        width: 350px;
        height: 350px;

        top: 100px;
        left: -180px;

        background:
          rgba(
            66,
            129,
            82,
            0.08
          );
      }


      .success-glow-right {
        width: 380px;
        height: 380px;

        top: 380px;
        right: -200px;

        background:
          rgba(
            91,
            15,
            34,
            0.07
          );
      }


      .success-shell {
        width: 100%;

        max-width: 790px;

        margin: auto;

        text-align: center;
      }


      /* Success icon */

      .success-icon-wrap {
        display: flex;

        justify-content: center;

        margin-bottom: 14px;
      }


      .success-icon-ring {
        width: 84px;
        height: 84px;

        display: grid;

        place-items: center;

        border:
          1px solid
          #cde2d2;

        border-radius:
          999px;

        background:
          rgba(
            238,
            248,
            241,
            0.65
          );

        box-shadow:
          0 0 0 8px
          rgba(
            230,
            244,
            234,
            0.45
          );
      }


      .success-icon {
        width: 62px;
        height: 62px;

        display: grid;

        place-items: center;

        border-radius:
          999px;

        background:
          linear-gradient(
            145deg,
            #37834f,
            #246b3d
          );

        color: white;

        box-shadow:
          0 10px 25px
          rgba(
            47,
            125,
            74,
            0.22
          );
      }


      .success-chip {
        width: fit-content;

        display: inline-flex;

        align-items: center;

        gap: 6px;

        margin-top: 7px;

        padding:
          7px 10px;

        border:
          1px solid
          #cde3d3;

        border-radius:
          999px;

        background:
          #f2faf4;

        color:
          var(--success);

        font-size: 8px;

        font-weight: 850;

        letter-spacing:
          0.11em;
      }


      .success-shell > h1 {
        margin:
          16px 0 10px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        color:
          #43111f;

        font-size:
          clamp(
            47px,
            6vw,
            65px
          );

        font-weight: 500;

        line-height: 0.98;

        letter-spacing:
          -0.045em;
      }


      .success-shell
        > h1 span {
        display: block;

        margin-top: 7px;

        color:
          #7e4d59;
      }


      .success-lead {
        max-width: 600px;

        margin:
          0 auto;

        color:
          var(--muted);

        font-size: 13px;

        line-height: 1.7;
      }


      .success-mini-trust {
        display: flex;

        justify-content:
          center;

        flex-wrap: wrap;

        gap: 14px;

        margin-top: 16px;
      }


      .success-mini-trust
        span {
        display: inline-flex;

        align-items: center;

        gap: 5px;

        color:
          #657269;

        font-size: 9px;
      }


      .success-mini-trust
        svg {
        color:
          var(--success);
      }


      /* Receipt */

      .success-order {
        margin-top: 34px;

        overflow: hidden;

        border:
          1px solid
          #e7d9d6;

        border-radius: 20px;

        background:
          rgba(
            255,
            255,
            255,
            0.92
          );

        text-align: left;

        box-shadow:
          0 20px 55px
          rgba(
            65,
            31,
            39,
            0.07
          );
      }


      .success-order-header {
        display: flex;

        align-items: center;

        justify-content:
          space-between;

        gap: 20px;

        padding:
          20px 23px;

        border-bottom:
          1px solid
          #eee1de;
      }


      .success-order-title {
        display: flex;

        align-items: center;

        gap: 10px;
      }


      .success-order-icon {
        width: 38px;
        height: 38px;

        flex-shrink: 0;

        display: grid;

        place-items: center;

        border-radius:
          10px;

        background:
          var(--brand-soft);

        color:
          var(--brand);
      }


      .success-order-title
        span {
        display: block;

        color:
          var(--brand);

        font-size: 8px;

        font-weight: 850;

        letter-spacing:
          0.1em;
      }


      .success-order-title
        h2 {
        margin:
          3px 0 0;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        color:
          #43111f;

        font-size: 22px;

        font-weight: 500;
      }


      .success-paid-badge {
        display: inline-flex;

        align-items: center;

        gap: 5px;

        padding:
          6px 9px;

        border-radius:
          999px;

        background:
          #e7f5eb;

        color:
          var(--success);

        font-size: 8px;

        font-weight: 800;

        text-transform:
          capitalize;
      }


      .success-amount-section {
        display: flex;

        align-items: center;

        justify-content:
          space-between;

        gap: 20px;

        margin:
          20px 23px 5px;

        padding:
          18px;

        border:
          1px solid
          #d7e7db;

        border-radius:
          14px;

        background:
          linear-gradient(
            135deg,
            #f8fcf9,
            #edf7f0
          );
      }


      .success-amount-section
        span {
        display: block;

        color:
          #62806b;

        font-size: 8px;

        font-weight: 850;

        letter-spacing:
          0.1em;
      }


      .success-amount-section
        strong {
        display: block;

        margin-top: 4px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        color:
          #245f38;

        font-size: 34px;

        font-weight: 500;
      }


      .success-amount-section
        small {
        display: block;

        margin-top: 3px;

        color:
          #708076;

        font-size: 8px;
      }


      .success-payment-mark {
        width: 43px;
        height: 43px;

        flex-shrink: 0;

        display: grid;

        place-items: center;

        border-radius:
          999px;

        background:
          var(--success);

        color: white;
      }


      .success-details {
        padding:
          12px 23px;
      }


      .success-row {
        display: grid;

        grid-template-columns:
          145px
          minmax(0, 1fr);

        gap: 18px;

        padding:
          10px 0;

        border-bottom:
          1px solid
          #f1e7e4;

        font-size: 10px;
      }


      .success-row:last-child {
        border-bottom: 0;
      }


      .success-row span {
        color:
          var(--muted);
      }


      .success-row strong {
        overflow: hidden;

        color:
          #4d343a;

        text-align: right;

        text-overflow:
          ellipsis;

        white-space: nowrap;
      }


      .success-security {
        display: flex;

        gap: 10px;

        margin:
          3px 23px 23px;

        padding: 13px;

        border:
          1px solid
          #e3d2d6;

        border-radius:
          11px;

        background:
          #f8eff1;
      }


      .success-security-icon {
        width: 34px;
        height: 34px;

        flex-shrink: 0;

        display: grid;

        place-items: center;

        border-radius:
          9px;

        background:
          white;

        color:
          var(--brand);
      }


      .success-security
        strong {
        display: block;

        color:
          #5d2a3a;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        font-size: 13px;

        font-weight: 500;
      }


      .success-security p {
        margin:
          3px 0 0;

        color:
          var(--muted);

        font-size: 8px;

        line-height: 1.55;
      }


      /* Progress */

      .success-progress-card {
        margin-top: 17px;

        padding:
          18px 22px;

        border:
          1px solid
          #e8dcda;

        border-radius:
          16px;

        background:
          rgba(
            255,
            255,
            255,
            0.72
          );
      }


      .success-progress-heading {
        display: flex;

        justify-content:
          space-between;

        align-items: center;

        gap: 20px;
      }


      .success-progress-heading
        > span {
        color:
          var(--muted);

        font-size: 8px;

        font-weight: 850;

        letter-spacing:
          0.1em;
      }


      .success-progress-heading
        > strong {
        color:
          var(--success);

        font-size: 9px;
      }


      .success-flow {
        display: flex;

        align-items:
          flex-start;

        justify-content:
          center;

        margin-top: 17px;
      }


      .success-flow-step {
        min-width: 83px;

        display: grid;

        justify-items: center;

        gap: 6px;
      }


      .success-flow-step
        > span {
        width: 28px;
        height: 28px;

        display: grid;

        place-items: center;

        border-radius:
          999px;

        background:
          var(--success);

        color: white;

        box-shadow:
          0 5px 12px
          rgba(
            47,
            125,
            74,
            0.16
          );
      }


      .success-flow-step
        strong {
        color:
          #66736a;

        font-size: 8px;

        font-weight: 650;

        white-space: nowrap;
      }


      .success-flow-line {
        flex: 1;

        min-width: 20px;

        padding-top: 13px;
      }


      .success-flow-line
        > span {
        display: block;

        width: 100%;
        height: 1px;

        background:
          #bcd9c4;
      }


      /* Actions */

      .success-next-heading {
        display: flex;

        align-items: center;

        justify-content:
          center;

        gap: 6px;

        margin-top: 28px;

        color:
          var(--muted);

        font-size: 9px;
      }


      .success-next-heading
        svg {
        color:
          var(--brand);
      }


      .success-next {
        display: grid;

        grid-template-columns:
          repeat(
            2,
            minmax(0, 1fr)
          );

        gap: 10px;

        margin-top: 11px;
      }


      .success-primary-action,
      .success-secondary-action {
        min-height: 64px;

        display: flex;

        align-items: center;

        gap: 10px;

        padding:
          10px 14px;

        border-radius:
          12px;

        cursor: pointer;

        text-align: left;

        transition:
          transform 160ms ease,
          box-shadow 160ms ease;
      }


      .success-primary-action {
        border: 0;

        background:
          linear-gradient(
            135deg,
            #65152b,
            #4d0c1e
          );

        color: white;

        box-shadow:
          0 10px 24px
          rgba(
            91,
            15,
            34,
            0.16
          );
      }


      .success-secondary-action {
        border:
          1px solid
          #e4d7d4;

        background:
          white;

        color:
          #4d2631;
      }


      .success-primary-action:hover,
      .success-secondary-action:hover {
        transform:
          translateY(-1px);
      }


      .success-primary-action
        > span,
      .success-secondary-action
        > span {
        min-width: 0;

        flex: 1;
      }


      .success-primary-action
        strong,
      .success-secondary-action
        strong {
        display: block;

        font-size: 10px;
      }


      .success-primary-action
        small,
      .success-secondary-action
        small {
        display: block;

        margin-top: 2px;

        font-size: 7px;

        opacity: 0.72;
      }


      .success-reset {
        margin-top: 18px;

        display: inline-flex;

        align-items: center;

        gap: 5px;

        padding: 5px;

        border: 0;

        background:
          transparent;

        color:
          var(--muted);

        cursor: pointer;

        font-size: 8px;
      }


      .success-reset:hover {
        color:
          var(--brand);
      }


      /* Empty */

      .success-empty {
        min-height:
          calc(
            100vh - 70px
          );

        display: grid;

        place-items: center;

        padding: 30px;

        background:
          #faf6f3;
      }


      .success-empty-card {
        width: 100%;

        max-width: 490px;

        padding:
          40px 32px;

        border:
          1px solid
          #e8d9d6;

        border-radius:
          20px;

        background:
          white;

        text-align: center;

        box-shadow:
          0 20px 55px
          rgba(
            65,
            31,
            39,
            0.07
          );
      }


      .success-empty-icon {
        width: 47px;
        height: 47px;

        display: grid;

        place-items: center;

        margin:
          0 auto 13px;

        border-radius:
          999px;

        background:
          var(--brand-soft);

        color:
          var(--brand);
      }


      .success-empty-card
        > span {
        color:
          var(--brand);

        font-size: 8px;

        font-weight: 850;

        letter-spacing:
          0.1em;
      }


      .success-empty-card h1 {
        margin:
          10px 0 8px;

        font-family:
          Georgia,
          "Times New Roman",
          serif;

        color:
          #43111f;

        font-size: 30px;

        font-weight: 500;
      }


      .success-empty-card p {
        max-width: 350px;

        margin:
          0 auto;

        color:
          var(--muted);

        font-size: 10px;

        line-height: 1.6;
      }


      .success-empty-card
        button {
        margin-top: 19px;
      }


      @media (
        max-width: 600px
      ) {
        .success-page {
          padding:
            40px 12px 80px;
        }


        .success-shell
          > h1 {
          font-size: 42px;
        }


        .success-lead {
          font-size: 11px;
        }


        .success-order-header {
          align-items:
            flex-start;

          flex-direction:
            column;

          padding: 17px;
        }


        .success-amount-section {
          margin:
            16px 17px 4px;

          padding: 15px;
        }


        .success-amount-section
          strong {
          font-size: 29px;
        }


        .success-details {
          padding:
            10px 17px;
        }


        .success-row {
          grid-template-columns:
            1fr;

          gap: 3px;
        }


        .success-row strong {
          text-align: left;
        }


        .success-security {
          margin:
            3px 17px 17px;
        }


        .success-progress-card {
          overflow: hidden;

          padding:
            16px 12px;
        }


        .success-flow {
          overflow-x: auto;

          justify-content:
            flex-start;

          padding-bottom: 5px;
        }


        .success-flow-step {
          min-width: 75px;
        }


        .success-flow-line {
          min-width: 25px;
        }


        .success-next {
          grid-template-columns:
            1fr;
        }


        .success-primary-action,
        .success-secondary-action {
          min-height: 61px;
        }
      }
    `}</style>
  );
}