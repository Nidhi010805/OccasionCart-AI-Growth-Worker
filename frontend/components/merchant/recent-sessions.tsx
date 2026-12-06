import Link from "next/link";

import {
  ArrowUpRight,
} from "lucide-react";

import {
  formatINR,
} from "@/lib/utils/currency";

import type {
  RecentSession,
} from "@/lib/types/analytics";

export function RecentSessions({
  sessions,
}: {
  sessions: RecentSession[];
}) {
  return (
    <section className="merchant-panel">
      <div className="merchant-panel-head">
        <div>
          <span>
            RECENT ACTIVITY
          </span>

          <h2>
            Recent Curations
          </h2>
        </div>

        <small>
          Latest shopping sessions
        </small>
      </div>

      {sessions.length === 0 ? (
        <div className="merchant-panel-empty">
          No shopping sessions yet.
        </div>
      ) : (
        <div className="merchant-session-list">
          {sessions.map(
            (session) => (
              <article
                key={
                  session.session_id
                }
                className="merchant-session-row"
              >
                <div className="merchant-session-main">
                  <strong>
                    {session.occasion ??
                      "Not specified"}
                  </strong>

                  <span>
                    {formatINR(
                      session.budget_paise
                    )}
                  </span>
                </div>

                <div className="merchant-session-status">
                  {session.status}
                </div>

                <time>
                  {formatDate(
                    session.created_at
                  )}
                </time>

                <Link
                  href={`/merchant/sessions/${session.session_id}`}
                  className="merchant-session-open"
                >
                  Open
                  <ArrowUpRight
                    size={13}
                  />
                </Link>
              </article>
            )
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

        .merchant-panel-head {
          display: flex;
          justify-content:
            space-between;
          align-items: flex-start;

          gap: 15px;

          margin-bottom: 18px;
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

        .merchant-panel-head
          small {
          color: var(--muted);

          font-size: 10px;
        }

        .merchant-session-list {
          display: grid;
        }

        .merchant-session-row {
          display: grid;

          grid-template-columns:
            minmax(0, 1.4fr)
            110px
            150px
            auto;

          align-items: center;

          gap: 15px;

          padding: 14px 0;

          border-bottom:
            1px solid
            var(--border);
        }

        .merchant-session-row:last-child {
          border-bottom: 0;
        }

        .merchant-session-main {
          min-width: 0;
        }

        .merchant-session-main
          strong {
          display: block;

          text-transform:
            capitalize;
        }

        .merchant-session-main
          span {
          display: block;

          margin-top: 4px;

          color: var(--muted);

          font-size: 11px;
        }

        .merchant-session-status {
          width: fit-content;

          padding: 5px 8px;

          border-radius: 999px;

          background:
            #f5eeeb;

          color: var(--brand);

          font-size: 9px;
          font-weight: 800;
        }

        .merchant-session-row time {
          color: var(--muted);

          font-size: 10px;
        }

        .merchant-session-open {
          display: inline-flex;
          align-items: center;
          gap: 4px;

          color: var(--brand);

          font-size: 11px;
          font-weight: 700;

          text-decoration: none;
        }

        .merchant-panel-empty {
          padding: 30px 0;

          text-align: center;

          color: var(--muted);

          font-size: 12px;
        }

        @media (max-width: 720px) {
          .merchant-session-row {
            grid-template-columns:
              1fr auto;
          }

          .merchant-session-row
            time {
            display: none;
          }

          .merchant-session-status {
            justify-self: end;
          }

          .merchant-session-open {
            grid-column: 2;
            justify-self: end;
          }
        }
      `}</style>
    </section>
  );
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