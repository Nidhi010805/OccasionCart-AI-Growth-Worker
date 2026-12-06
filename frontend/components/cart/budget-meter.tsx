import {
  Wallet,
} from "lucide-react";

import {
  formatINR,
} from "@/lib/utils/currency";


export function BudgetMeter({
  total,
  budget,
  remaining,
}: {
  total: number;
  budget: number;
  remaining: number;
}) {
  const percent =
    budget > 0
      ? Math.min(
          100,
          Math.round(
            (total / budget) * 100
          )
        )
      : 0;

  const remainingPercent =
    Math.max(
      0,
      100 - percent
    );

  return (
    <div className="budget-meter">
      <div className="budget-meter-head">
        <div>
          <span>
            CURRENT LOOK
          </span>

          <strong>
            {formatINR(total)}
          </strong>

          <small>
            of {formatINR(budget)}
          </small>
        </div>

        <div className="budget-meter-icon">
          <Wallet size={18} />
        </div>
      </div>

      <div className="budget-meter-progress">
        <div
          style={{
            width: `${percent}%`,
          }}
        />
      </div>

      <div className="budget-meter-percent">
        <span>
          {percent}% used
        </span>

        <span>
          {remainingPercent}% available
        </span>
      </div>

      <div className="budget-meter-stats">
        <div>
          <span>
            Budget
          </span>

          <strong>
            {formatINR(budget)}
          </strong>
        </div>

        <div>
          <span>
            Remaining
          </span>

          <strong className="budget-meter-remaining">
            {formatINR(
              remaining
            )}
          </strong>
        </div>
      </div>

      <div className="budget-meter-status">
        <span />

        <div>
          <strong>
            Budget protected
          </strong>

          <p>
            Your current cart remains
            within the selected budget.
          </p>
        </div>
      </div>

      <style jsx>{`
        .budget-meter {
          display: grid;
          gap: 15px;
        }

        .budget-meter-head {
          display: flex;
          justify-content:
            space-between;
          align-items:
            flex-start;
          gap: 15px;
        }

        .budget-meter-head
          > div:first-child
          > span {
          display: block;

          color:
            var(--muted);

          font-size: 8px;
          font-weight: 800;

          letter-spacing:
            0.1em;
        }

        .budget-meter-head
          strong {
          display: block;

          margin-top: 5px;

          font-family:
            Georgia,
            "Times New Roman",
            serif;

          font-size: 32px;
          font-weight: 500;

          line-height: 1;

          color:
            #43111f;
        }

        .budget-meter-head
          small {
          display: block;

          margin-top: 5px;

          color:
            var(--muted);

          font-size: 9px;
        }

        .budget-meter-icon {
          width: 36px;
          height: 36px;

          display: grid;
          place-items: center;

          border-radius:
            10px;

          background:
            var(--brand-soft);

          color:
            var(--brand);
        }

        .budget-meter-progress {
          width: 100%;
          height: 7px;

          overflow: hidden;

          border-radius:
            999px;

          background:
            #efe4e1;
        }

        .budget-meter-progress
          > div {
          height: 100%;

          border-radius:
            999px;

          background:
            linear-gradient(
              90deg,
              #8b304b,
              #5b1429
            );

          transition:
            width 220ms ease;
        }

        .budget-meter-percent {
          display: flex;
          justify-content:
            space-between;

          gap: 10px;

          margin-top: -6px;

          color:
            var(--muted);

          font-size: 8px;
        }

        .budget-meter-stats {
          display: grid;

          grid-template-columns:
            repeat(
              2,
              minmax(0, 1fr)
            );

          gap: 9px;
        }

        .budget-meter-stats
          > div {
          padding: 11px;

          border:
            1px solid
            #eee1de;

          border-radius:
            10px;

          background:
            #fffdfb;
        }

        .budget-meter-stats span {
          display: block;

          color:
            var(--muted);

          font-size: 8px;
        }

        .budget-meter-stats
          strong {
          display: block;

          margin-top: 4px;

          font-size: 11px;
        }

        .budget-meter-remaining {
          color:
            var(--success);
        }

        .budget-meter-status {
          display: flex;

          gap: 9px;

          padding: 11px;

          border-radius:
            10px;

          background:
            #edf6ef;
        }

        .budget-meter-status
          > span {
          width: 8px;
          height: 8px;

          flex-shrink: 0;

          margin-top: 3px;

          border-radius:
            999px;

          background:
            #3b7a50;
        }

        .budget-meter-status
          strong {
          display: block;

          color:
            #347249;

          font-size: 9px;
        }

        .budget-meter-status p {
          margin:
            3px 0 0;

          color:
            var(--muted);

          font-size: 8px;

          line-height: 1.45;
        }

        @media (
          max-width: 420px
        ) {
          .budget-meter-stats {
            grid-template-columns:
              1fr;
          }
        }
      `}</style>
    </div>
  );
}