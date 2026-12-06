import {
  formatINR,
} from "@/lib/utils/currency";

import type {
  RecentOrder,
} from "@/lib/types/analytics";

export function RecentOrders({
  orders,
}: {
  orders: RecentOrder[];
}) {
  return (
    <section className="merchant-panel merchant-orders-panel">
      <div className="merchant-panel-head">
        <div>
          <span>
            PAYMENT ACTIVITY
          </span>

          <h2>
            Recent Orders
          </h2>
        </div>
      </div>

      {orders.length === 0 ? (
        <div className="merchant-panel-empty">
          No payment orders yet.
        </div>
      ) : (
        <div className="merchant-orders-table-wrap">
          <table className="merchant-orders-table">
            <thead>
              <tr>
                <th>
                  ORDER
                </th>

                <th>
                  AMOUNT
                </th>

                <th>
                  STATUS
                </th>

                <th>
                  RAZORPAY
                </th>

                <th>
                  CREATED
                </th>
              </tr>
            </thead>

            <tbody>
              {orders.map(
                (order) => (
                  <tr
                    key={
                      order.order_id
                    }
                  >
                    <td>
                      <code>
                        {shortId(
                          order.order_id
                        )}
                      </code>
                    </td>

                    <td>
                      <strong>
                        {formatINR(
                          order.amount_paise
                        )}
                      </strong>
                    </td>

                    <td>
                      <span
                        className={`merchant-order-status merchant-order-${order.status.toLowerCase()}`}
                      >
                        {
                          order.status
                        }
                      </span>
                    </td>

                    <td>
                      <code>
                        {shortId(
                          order.razorpay_order_id
                        )}
                      </code>
                    </td>

                    <td>
                      {formatDate(
                        order.created_at
                      )}
                    </td>
                  </tr>
                )
              )}
            </tbody>
          </table>
        </div>
      )}

      <style jsx>{`
        .merchant-panel {
          border:
            1px solid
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

        .merchant-orders-table-wrap {
          margin-top: 17px;

          overflow-x: auto;
        }

        .merchant-orders-table {
          width: 100%;

          min-width: 680px;

          border-collapse:
            collapse;
        }

        .merchant-orders-table th {
          padding:
            10px 12px;

          text-align: left;

          color: var(--muted);

          font-size: 9px;
          letter-spacing:
            0.09em;

          border-bottom:
            1px solid
            var(--border);
        }

        .merchant-orders-table td {
          padding:
            14px 12px;

          border-bottom:
            1px solid
            var(--border);

          font-size: 12px;
        }

        .merchant-orders-table
          tr:last-child td {
          border-bottom: 0;
        }

        .merchant-orders-table
          code {
          color: var(--muted);

          font-size: 10px;
        }

        .merchant-order-status {
          display: inline-flex;

          padding: 5px 8px;

          border-radius: 999px;

          background:
            #f2ebe8;

          font-size: 9px;
          font-weight: 800;
        }

        .merchant-order-paid {
          background:
            #e7f5eb;

          color: #24663b;
        }

        .merchant-order-failed {
          background:
            #fff0f2;

          color: #8b2334;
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

function shortId(
  value: string
) {
  if (value.length <= 14) {
    return value;
  }

  return `${value.slice(
    0,
    7
  )}…${value.slice(-5)}`;
}

function formatDate(
  value: string
) {
  return new Intl.DateTimeFormat(
    "en-IN",
    {
      dateStyle: "medium",
      timeStyle: "short",
    }
  ).format(
    new Date(value)
  );
}