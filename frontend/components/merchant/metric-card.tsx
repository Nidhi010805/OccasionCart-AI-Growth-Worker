import type {
  ReactNode,
} from "react";

export function MetricCard({
  label,
  value,
  helper,
  icon,
}: {
  label: string;
  value: string;
  helper?: string;
  icon?: ReactNode;
}) {
  return (
    <article className="merchant-metric-card">
      <div className="merchant-metric-head">
        <span>{label}</span>

        {icon && (
          <div className="merchant-metric-icon">
            {icon}
          </div>
        )}
      </div>

      <div className="merchant-metric-value">
        {value}
      </div>

      {helper && (
        <div className="merchant-metric-helper">
          {helper}
        </div>
      )}

      <style jsx>{`
        .merchant-metric-card {
          min-height: 128px;
          padding: 18px;

          border: 1px solid var(--border);
          border-radius: 12px;

          background: #ffffff;

          box-shadow:
            0 6px 22px
            rgba(62, 31, 37, 0.035);
        }

        .merchant-metric-head {
          display: flex;
          justify-content: space-between;
          align-items: center;
          gap: 12px;
        }

        .merchant-metric-head > span {
          color: var(--muted);

          font-size: 10px;
          font-weight: 800;

          text-transform: uppercase;
          letter-spacing: 0.08em;
        }

        .merchant-metric-icon {
          width: 30px;
          height: 30px;

          display: grid;
          place-items: center;

          border-radius: 8px;

          background: var(--brand-soft);
          color: var(--brand);
        }

        .merchant-metric-value {
          margin-top: 16px;

          font-family:
            Georgia,
            "Times New Roman",
            serif;

          font-size: 30px;
          line-height: 1;

          color: var(--foreground);
        }

        .merchant-metric-helper {
          margin-top: 8px;

          color: var(--muted);

          font-size: 11px;
          line-height: 1.4;
        }
      `}</style>
    </article>
  );
}