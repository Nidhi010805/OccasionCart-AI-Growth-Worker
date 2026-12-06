import {
  CheckCircle2,
  ReceiptText,
} from "lucide-react";

import {
  formatINR,
} from "@/lib/utils/currency";

import type {
  AgentCart,
} from "@/lib/types/agent";


export function CheckoutSummary({
  cart,
}: {
  cart: AgentCart;
}) {
  return (
    <div className="checkout-summary">
      <div className="checkout-summary-top">
        <div className="checkout-summary-icon">
          <ReceiptText size={17} />
        </div>

        <div>
          <span>
            PAYMENT SUMMARY
          </span>

          <h3>
            Final payable
          </h3>
        </div>
      </div>

      <div className="checkout-summary-row">
        <span>
          Cart version
        </span>

        <strong>
          #{cart.cart_version}
        </strong>
      </div>

      <div className="checkout-summary-row">
        <span>
          Items
        </span>

        <strong>
          {cart.items.length}
        </strong>
      </div>

      <div className="checkout-summary-row">
        <span>
          Budget
        </span>

        <strong>
          {formatINR(
            cart.budget_paise
          )}
        </strong>
      </div>

      <div className="checkout-summary-total">
        <span>
          TOTAL PAYABLE
        </span>

        <strong>
          {formatINR(
            cart.total_paise
          )}
        </strong>

        <small>
          Exact backend-controlled amount
        </small>
      </div>

      <div className="checkout-summary-safe">
        <CheckCircle2 size={14} />

        <div>
          <strong>
            Within approved cart
          </strong>

          <span>
            Payment amount matches
            the active checkout.
          </span>
        </div>
      </div>

      <style jsx>{`
        .checkout-summary {
          display: grid;
          gap: 0;
        }

        .checkout-summary-top {
          display: flex;
          align-items: center;
          gap: 10px;

          padding-bottom: 14px;

          border-bottom:
            1px solid
            #eee1de;
        }

        .checkout-summary-icon {
          width: 35px;
          height: 35px;

          flex-shrink: 0;

          display: grid;
          place-items: center;

          border-radius: 10px;

          background:
            var(--brand-soft);

          color:
            var(--brand);
        }

        .checkout-summary-top
          span {
          display: block;

          color:
            var(--brand);

          font-size: 8px;
          font-weight: 800;

          letter-spacing:
            0.1em;
        }

        .checkout-summary-top
          h3 {
          margin:
            3px 0 0;

          font-family:
            Georgia,
            "Times New Roman",
            serif;

          color:
            #43111f;

          font-size: 19px;
          font-weight: 500;
        }

        .checkout-summary-row {
          display: flex;

          justify-content:
            space-between;

          align-items: center;

          gap: 14px;

          padding:
            11px 0;

          border-bottom:
            1px solid
            #eee1de;

          font-size: 10px;
        }

        .checkout-summary-row
          span {
          color:
            var(--muted);
        }

        .checkout-summary-row
          strong {
          color:
            #4c343a;
        }

        .checkout-summary-total {
          margin-top: 15px;

          padding: 14px;

          border:
            1px solid
            #e4d1d6;

          border-radius:
            11px;

          background:
            linear-gradient(
              145deg,
              #fff8f9,
              #f8edef
            );
        }

        .checkout-summary-total
          > span {
          display: block;

          color:
            var(--muted);

          font-size: 8px;
          font-weight: 800;

          letter-spacing:
            0.09em;
        }

        .checkout-summary-total
          > strong {
          display: block;

          margin-top: 5px;

          font-family:
            Georgia,
            "Times New Roman",
            serif;

          color:
            var(--brand);

          font-size: 28px;
          font-weight: 500;
        }

        .checkout-summary-total
          > small {
          display: block;

          margin-top: 4px;

          color:
            var(--muted);

          font-size: 8px;
        }

        .checkout-summary-safe {
          display: flex;

          gap: 7px;

          margin-top: 12px;

          padding: 10px;

          border-radius:
            9px;

          background:
            #edf6ef;

          color:
            var(--success);
        }

        .checkout-summary-safe
          > svg {
          flex-shrink: 0;

          margin-top: 1px;
        }

        .checkout-summary-safe
          strong {
          display: block;

          font-size: 9px;
        }

        .checkout-summary-safe
          span {
          display: block;

          margin-top: 2px;

          color:
            var(--muted);

          font-size: 8px;
        }
      `}</style>
    </div>
  );
}