"use client";

import {
  CreditCard,
  LoaderCircle,
  LockKeyhole,
} from "lucide-react";

import {
  formatINR,
} from "@/lib/utils/currency";


export function RazorpayButton({
  amount,
  loading,
  disabled,
  onClick,
}: {
  amount: number;
  loading: boolean;
  disabled: boolean;
  onClick: () => void;
}) {
  const isDisabled =
    disabled || loading;

  return (
    <div className="razorpay-action">
      <button
        type="button"
        className="razorpay-button"
        disabled={isDisabled}
        onClick={onClick}
      >
        <span className="razorpay-button-icon">
          {loading ? (
            <LoaderCircle
              size={17}
              className="razorpay-spinner"
            />
          ) : (
            <CreditCard
              size={17}
            />
          )}
        </span>

        <span className="razorpay-button-content">
          <span className="razorpay-button-label">
            {loading
              ? "Opening secure payment..."
              : "Pay securely"}
          </span>

          {!loading && (
            <strong>
              {formatINR(amount)}
            </strong>
          )}
        </span>

        {!loading && (
          <LockKeyhole
            size={14}
            className="razorpay-lock"
          />
        )}
      </button>

      <div className="razorpay-caption">
        <LockKeyhole size={11} />

        <span>
          Secure checkout powered by Razorpay
        </span>
      </div>

      <style jsx>{`
        .razorpay-action {
          width: 100%;
        }

        .razorpay-button {
          position: relative;

          width: 100%;
          min-height: 54px;

          display: flex;
          align-items: center;

          gap: 11px;

          padding:
            9px 14px;

          border: 0;
          border-radius: 12px;

          background:
            linear-gradient(
              135deg,
              #65152b 0%,
              #4e0c1e 100%
            );

          color: white;

          cursor: pointer;

          box-shadow:
            0 10px 24px
            rgba(
              91,
              15,
              34,
              0.2
            );

          transition:
            transform 160ms ease,
            box-shadow 160ms ease,
            opacity 160ms ease;
        }

        .razorpay-button:hover:not(
            :disabled
          ) {
          transform:
            translateY(-1px);

          box-shadow:
            0 14px 30px
            rgba(
              91,
              15,
              34,
              0.27
            );
        }

        .razorpay-button:active:not(
            :disabled
          ) {
          transform:
            translateY(0);
        }

        .razorpay-button:disabled {
          cursor: not-allowed;

          opacity: 0.55;

          box-shadow: none;
        }

        .razorpay-button-icon {
          width: 34px;
          height: 34px;

          flex-shrink: 0;

          display: grid;
          place-items: center;

          border-radius: 9px;

          background:
            rgba(
              255,
              255,
              255,
              0.12
            );

          border:
            1px solid
            rgba(
              255,
              255,
              255,
              0.12
            );
        }

        .razorpay-button-content {
          min-width: 0;

          flex: 1;

          display: flex;
          align-items: center;
          justify-content:
            space-between;

          gap: 10px;

          text-align: left;
        }

        .razorpay-button-label {
          font-size: 11px;
          font-weight: 700;
        }

        .razorpay-button-content
          strong {
          white-space: nowrap;

          font-family:
            Georgia,
            "Times New Roman",
            serif;

          font-size: 18px;
          font-weight: 500;
        }

        .razorpay-lock {
          flex-shrink: 0;

          opacity: 0.75;
        }

        .razorpay-caption {
          display: flex;
          align-items: center;
          justify-content: center;

          gap: 5px;

          margin-top: 8px;

          color:
            var(--muted);

          font-size: 8px;
        }

        .razorpay-caption
          svg {
          color:
            var(--brand);
        }

        :global(
          .razorpay-spinner
        ) {
          animation:
            razorpay-spin
            0.8s linear
            infinite;
        }

        @keyframes razorpay-spin {
          to {
            transform:
              rotate(360deg);
          }
        }

        @media (
          max-width: 520px
        ) {
          .razorpay-button {
            min-height: 56px;

            border-radius: 13px;
          }

          .razorpay-button-content
            strong {
            font-size: 17px;
          }

          .razorpay-caption {
            margin-top: 7px;
          }
        }
      `}</style>
    </div>
  );
}