import {
  formatINR,
} from "@/lib/utils/currency";

import type {
  CategoryPerformance,
} from "@/lib/types/analytics";

export function CategoryPerformanceList({
  items,
}: {
  items: CategoryPerformance[];
}) {
  const maxRevenue =
    Math.max(
      1,
      ...items.map(
        (item) =>
          item.revenue_paise
      )
    );

  return (
    <section className="merchant-panel">
      <div className="merchant-panel-head">
        <div>
          <span>
            VALUE LIFT
          </span>

          <h2>
            Category Performance
          </h2>
        </div>
      </div>

      {items.length === 0 ? (
        <div className="merchant-panel-empty">
          Category performance
          appears after paid orders.
        </div>
      ) : (
        <div className="merchant-category-list">
          {items.map(
            (item) => {
              const width =
                Math.max(
                  6,
                  Math.round(
                    (item.revenue_paise /
                      maxRevenue) *
                      100
                  )
                );

              return (
                <div
                  key={
                    item.category
                  }
                  className="merchant-category-item"
                >
                  <div className="merchant-category-top">
                    <div>
                      <strong>
                        {item.category}
                      </strong>

                      <span>
                        {item.quantity}{" "}
                        units
                      </span>
                    </div>

                    <strong>
                      {formatINR(
                        item.revenue_paise
                      )}
                    </strong>
                  </div>

                  <div className="merchant-category-track">
                    <div
                      className="merchant-category-fill"
                      style={{
                        width: `${width}%`,
                      }}
                    />
                  </div>
                </div>
              );
            }
          )}
        </div>
      )}

      <style jsx>{`
        .merchant-panel {
          border: 1px solid
            var(--border);

          border-radius: 14px;

          background: white;

          padding: 22px;
        }

        .merchant-panel-head
          span {
          color: var(--muted);

          font-size: 10px;
          font-weight: 800;

          letter-spacing:
            0.11em;
        }

        .merchant-panel-head h2 {
          margin: 5px 0 0;

          font-size: 24px;

          color: #541023;
        }

        .merchant-category-list {
          display: grid;
          gap: 17px;

          margin-top: 20px;
        }

        .merchant-category-item {
          display: grid;
          gap: 8px;
        }

        .merchant-category-top {
          display: flex;

          justify-content:
            space-between;

          gap: 14px;

          align-items: flex-end;
        }

        .merchant-category-top
          > div {
          display: grid;
          gap: 3px;
        }

        .merchant-category-top
          span {
          color: var(--muted);

          font-size: 10px;
        }

        .merchant-category-track {
          height: 7px;

          overflow: hidden;

          border-radius: 999px;

          background:
            #f1e7e3;
        }

        .merchant-category-fill {
          height: 100%;

          border-radius: 999px;

          background:
            var(--brand);
        }

        .merchant-panel-empty {
          padding: 30px 0;

          text-align: center;

          color: var(--muted);

          font-size: 12px;
        }
      `}</style>
    </section>
  );
}