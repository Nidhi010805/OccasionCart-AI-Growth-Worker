"use client";

import {
  AlertTriangle,
  CheckCircle,
  CreditCard,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  ShoppingBag,
  Sparkles,
  XCircle,
} from "lucide-react";

import type {
  ReactNode,
} from "react";

import type {
  AuditEvent,
} from "@/lib/types/audit";


interface EventTypeConfig {
  label: string;

  description?: (
    event: AuditEvent
  ) => string;

  icon: ReactNode;

  color:
    | "success"
    | "warning"
    | "danger"
    | "info";

  category:
    | "creation"
    | "mutation"
    | "validation"
    | "approval"
    | "payment"
    | "recovery"
    | "commerce";
}


const EVENT_TYPE_MAP:
Record<string, EventTypeConfig> = {
  SESSION_CREATED: {
    label:
      "Shopping session started",
    icon:
      <ShoppingBag size={18} />,
    color: "info",
    category: "creation",
  },

  INTENT_PARSED: {
    label:
      "Shopping intent understood",

    description: (event) => {
      const occasion =
        event.metadata_json
          ?.occasion as
          | string
          | undefined;

      const budget =
        event.metadata_json
          ?.budget_paise as
          | number
          | undefined;

      if (
        occasion
        && budget
      ) {
        return (
          `${occasion} · Budget ` +
          `₹${formatINR(budget)}`
        );
      }

      return (
        event.message
        || "Intent parsed"
      );
    },

    icon:
      <Sparkles size={18} />,

    color: "success",
    category: "creation",
  },


  PLAN_CREATED: {
    label:
      "Look generated",

    description: (event) => {
      const count =
        event.metadata_json
          ?.product_count as
          | number
          | undefined;

      const total =
        event.metadata_json
          ?.total_paise as
          | number
          | undefined;

      const cs =
        event.metadata_json
          ?.has_cross_sell_suggestions as
          | boolean
          | undefined;

      if (
        count
        && total
      ) {
        const suffix =
          cs
            ? " (with cross-sell)"
            : "";

        return (
          `${count} products · ` +
          `₹${formatINR(total)}` +
          suffix
        );
      }

      return (
        "Complete look generated"
      );
    },

    icon:
      <Sparkles size={18} />,

    color: "success",
    category: "creation",
  },


  CART_CREATED: {
    label:
      "Cart created",

    icon:
      <ShoppingBag size={18} />,

    color: "info",
    category: "creation",
  },


  PRODUCT_ADDED: {
    label:
      "Product added",

    description: (event) => {
      const price =
        event.metadata_json
          ?.unit_price_paise as
          | number
          | undefined;

      const total =
        event.metadata_json
          ?.cart_total_paise as
          | number
          | undefined;

      if (
        price
        && total
      ) {
        return (
          `₹${formatINR(price)} · ` +
          `Cart total: ` +
          `₹${formatINR(total)}`
        );
      }

      return (
        "Product added to cart"
      );
    },

    icon:
      <ShoppingBag size={18} />,

    color: "info",
    category: "mutation",
  },


  CROSS_SELL_OFFERED: {
    label:
      "Cross-sell offered",

    description: (event) => {
      const suggestions =
        event.metadata_json
          ?.suggestions as
          | Array<unknown>
          | undefined;

      const count =
        suggestions?.length || 0;

      return (
        `${count} optional product` +
        `${count !== 1 ? "s" : ""}`
      );
    },

    icon:
      <ShoppingBag size={18} />,

    color: "info",
    category: "commerce",
  },


  CROSS_SELL_ACCEPTED: {
    label:
      "Cross-sell accepted",

    description: (event) => {
      const oldTotal =
        event.metadata_json
          ?.old_total_paise as
          | number
          | undefined;

      const newTotal =
        event.metadata_json
          ?.new_total_paise as
          | number
          | undefined;

      const added =
        event.metadata_json
          ?.added_value_paise as
          | number
          | undefined;

      if (
        oldTotal !== undefined
        && newTotal !== undefined
      ) {
        return (
          `₹${formatINR(oldTotal)} ` +
          `→ ₹${formatINR(newTotal)} ` +
          `(+₹${formatINR(added || 0)})`
        );
      }

      return (
        "Optional product added"
      );
    },

    icon:
      <CheckCircle size={18} />,

    color: "success",
    category: "commerce",
  },


  AGENT_QUOTE_AUTHORIZED: {
    label:
      "AI buyer quote authorized",

    description: (event) => {
      const amount =
        event.metadata_json
          ?.amount_paise as
          | number
          | undefined;

      const limit =
        event.metadata_json
          ?.max_amount_paise as
          | number
          | undefined;

      if (
        amount !== undefined
        && limit !== undefined
      ) {
        return (
          `₹${formatINR(amount)} authorized · ` +
          `ceiling ₹${formatINR(limit)}`
        );
      }

      return (
        "Exact bounded quote authorized by AI buyer"
      );
    },

    icon:
      <ShieldCheck size={18} />,

    color: "success",
    category: "commerce",
  },


  APPROVAL_GRANTED: {
    label:
      "Cart approved",

    description: (event) => {
      const version =
        event.metadata_json
          ?.cart_version as
          | number
          | undefined;

      const amount =
        event.metadata_json
          ?.approved_amount_paise as
          | number
          | undefined;

      if (
        version
        && amount !== undefined
      ) {
        return (
          `v${version} · ` +
          `₹${formatINR(amount)}`
        );
      }

      return (
        "Cart approved"
      );
    },

    icon:
      <ShieldCheck size={18} />,

    color: "success",
    category: "approval",
  },


  APPROVAL_INVALIDATED: {
    label:
      "Approval invalidated",

    description: (event) => {
      const version =
        event.metadata_json
          ?.approved_cart_version as
          | number
          | undefined;

      return version
        ? (
          `Previous approval ` +
          `for v${version} invalid`
        )
        : (
          "Cart changed after approval"
        );
    },

    icon:
      <ShieldAlert size={18} />,

    color: "warning",
    category: "approval",
  },


  APPROVAL_USED: {
    label:
      "Approval used",

    description: (event) => {
      const amount =
        event.metadata_json
          ?.approved_amount_paise as
          | number
          | undefined;

      return amount
        ? `₹${formatINR(amount)}`
        : "Payment authorized";
    },

    icon:
      <CheckCircle size={18} />,

    color: "success",
    category: "approval",
  },


  CHECKOUT_VALIDATED: {
    label:
      "Checkout validated",

    description: (event) => {
      const amount =
        event.metadata_json
          ?.amount_paise as
          | number
          | undefined;

      return amount
        ? `₹${formatINR(amount)}`
        : "Cart passed validation";
    },

    icon:
      <CheckCircle size={18} />,

    color: "success",
    category: "validation",
  },


  CHECKOUT_BLOCKED: {
    label:
      "Checkout validation failed",

    description: (event) => {
      const violations =
        event.metadata_json
          ?.violations as
          | Array<{
              message?: string;
            }>
          | undefined;

      if (
        violations
        && violations.length > 0
      ) {
        return (
          violations[0]?.message
          || "Validation failed"
        );
      }

      return (
        "Cart failed pre-checkout validation"
      );
    },

    icon:
      <AlertTriangle size={18} />,

    color: "danger",
    category: "validation",
  },


  RECOVERY_REQUIRED: {
    label:
      "Recovery required",

    description: (event) => {
      const issues =
        event.metadata_json
          ?.issues as
          | Array<unknown>
          | undefined;

      const count =
        issues?.length || 0;

      return (
        `${count} issue` +
        `${count !== 1 ? "s" : ""}` +
        ` detected`
      );
    },

    icon:
      <AlertTriangle size={18} />,

    color: "warning",
    category: "recovery",
  },


  RECOVERY_CANDIDATES_GENERATED: {
    label:
      "Recovery candidates found",

    description: (event) => {
      const count =
        event.metadata_json
          ?.candidate_count as
          | number
          | undefined;

      return (
        `${count || 0} replacement` +
        `${count !== 1 ? "s" : ""}` +
        ` available`
      );
    },

    icon:
      <RefreshCw size={18} />,

    color: "info",
    category: "recovery",
  },


  RECOVERY_REPLACEMENT_APPLIED: {
    label:
      "Recovery applied",

    description: (event) => {
      const oldVersion =
        event.metadata_json
          ?.previous_cart_version as
          | number
          | undefined;

      const newVersion =
        event.metadata_json
          ?.new_cart_version as
          | number
          | undefined;

      const oldTotal =
        event.metadata_json
          ?.previous_total_paise as
          | number
          | undefined;

      const newTotal =
        event.metadata_json
          ?.new_total_paise as
          | number
          | undefined;

      if (
        oldVersion !== undefined
        && newVersion !== undefined
        && oldTotal !== undefined
        && newTotal !== undefined
      ) {
        return (
          `v${oldVersion} → v${newVersion} · ` +
          `₹${formatINR(oldTotal)} → ` +
          `₹${formatINR(newTotal)}`
        );
      }

      return (
        "Replacement applied to cart"
      );
    },

    icon:
      <CheckCircle size={18} />,

    color: "success",
    category: "recovery",
  },


  RAZORPAY_ORDER_CREATED: {
    label:
      "Razorpay order created",

    description: (event) => {
      const amount =
        event.metadata_json
          ?.amount_paise as
          | number
          | undefined;

      return amount
        ? `₹${formatINR(amount)}`
        : "Payment order created";
    },

    icon:
      <CreditCard size={18} />,

    color: "info",
    category: "payment",
  },


  PAYMENT_SUCCESS: {
    label:
      "Payment verified",

    description: (event) => {
      const amount =
        event.metadata_json
          ?.amount_paise as
          | number
          | undefined;

      return amount
        ? `₹${formatINR(amount)}`
        : "Payment completed";
    },

    icon:
      <CheckCircle size={18} />,

    color: "success",
    category: "payment",
  },


  PAYMENT_FAILED: {
    label:
      "Payment failed",

    description: (event) => {
      const reason =
        event.metadata_json
          ?.reason as
          | string
          | undefined;

      return (
        reason
        || "Unknown reason"
      );
    },

    icon:
      <XCircle size={18} />,

    color: "danger",
    category: "payment",
  },
};


function formatINR(
  paise: number | undefined,
): string {
  if (
    paise === undefined
  ) {
    return "0";
  }

  const rupees =
    paise / 100;

  return new Intl.NumberFormat(
    "en-IN",
    {
      minimumFractionDigits: 0,
      maximumFractionDigits: 2,
    }
  ).format(
    rupees
  );
}


function getActorLabel(
  actorType: string
): string {
  const map:
    Record<string, string> = {
      USER: "Customer",
      SYSTEM: "System",
      AGENT: "AI Agent",
      MERCHANT: "Merchant",
      PAYMENT_PROVIDER: "Payment",
    };

  return (
    map[actorType]
    || actorType
  );
}


function getColorClass(
  color:
    | "success"
    | "warning"
    | "danger"
    | "info"
): string {
  switch (color) {
    case "success":
      return "#2f7d4a";

    case "warning":
      return "#a86f18";

    case "danger":
      return "#9a263c";

    case "info":
      return "#5b0f22";

    default:
      return "#79696a";
  }
}


export function AuditTimelinePremium({
  events,
}: {
  events: AuditEvent[];
}) {
  if (
    events.length === 0
  ) {
    return (
      <div className="audit-empty">
        <p>
          No audit events have been
          recorded for this session yet.
        </p>
      </div>
    );
  }


  return (
    <div className="audit-timeline-container">
      {events.map(
        (
          event,
          index,
        ) => {
          const config =
            EVENT_TYPE_MAP[
              event.event_type
            ] || {
              label:
                event.event_type
                  .replaceAll(
                    "_",
                    " "
                  )
                  .toLowerCase(),

              icon:
                <ShoppingBag
                  size={18}
                />,

              color:
                "info" as const,

              category:
                "creation" as const,
            };


          const isLast =
            index
            === events.length - 1;


          const markerColor =
            getColorClass(
              config.color
            );


          const actor =
            getActorLabel(
              event.actor_type
            );


          return (
            <article
              key={event.id}
              className="audit-event-row"
            >
              <div className="audit-marker-column">
                <div
                  className="audit-marker"
                  style={{
                    borderColor:
                      markerColor,
                    color:
                      markerColor,
                  }}
                >
                  {config.icon}
                </div>


                {!isLast && (
                  <div
                    className="audit-line"
                    style={{
                      backgroundColor:
                        markerColor,
                    }}
                  />
                )}
              </div>


              <div className="audit-content">
                <div className="audit-event-head">
                  <div>
                    <h4 className="audit-event-label">
                      {config.label}
                    </h4>


                    {config.description && (
                      <p className="audit-event-desc">
                        {config.description(
                          event
                        )}
                      </p>
                    )}


                    {event.message
                      && !config.description
                      && (
                        <p
                          className="audit-event-message"
                          style={{
                            color:
                              "var(--muted)",
                            fontSize:
                              "13px",
                          }}
                        >
                          {event.message}
                        </p>
                      )}
                  </div>


                  <time
                    className="audit-timestamp"
                    dateTime={
                      event.created_at
                    }
                  >
                    {new Intl.DateTimeFormat(
                      "en-IN",
                      {
                        dateStyle:
                          "short",
                        timeStyle:
                          "short",
                      }
                    ).format(
                      new Date(
                        event.created_at
                      )
                    )}
                  </time>
                </div>


                <div className="audit-actor">
                  <span className="actor-label">
                    {actor}
                  </span>
                </div>


                {Object.keys(
                  event.metadata_json
                  || {}
                ).length > 0 && (
                  <details className="audit-details">
                    <summary>
                      View event details
                    </summary>


                    <div className="audit-metadata">
                      <code>
                        {JSON.stringify(
                          event.metadata_json,
                          null,
                          2
                        )}
                      </code>
                    </div>
                  </details>
                )}
              </div>
            </article>
          );
        }
      )}


      <style jsx>{`
        .audit-timeline-container {
          display: flex;
          flex-direction: column;
          gap: 0;
        }

        .audit-event-row {
          display: grid;
          grid-template-columns:
            auto 1fr;
          gap: 20px;
          margin-bottom: 2px;
          position: relative;
        }

        .audit-marker-column {
          display: flex;
          flex-direction: column;
          align-items: center;
          position: relative;
        }

        .audit-marker {
          width: 40px;
          height: 40px;
          border: 2px solid;
          border-radius: 50%;
          background: #ffffff;
          display: flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
          z-index: 10;
        }

        .audit-line {
          width: 2px;
          flex: 1;
          margin-top: 8px;
          opacity: 0.3;
        }

        .audit-content {
          padding: 16px 18px;
          border:
            1px solid var(--border);
          border-radius:
            var(--radius-md);
          background: #ffffff;
          box-shadow:
            0 6px 22px
            rgba(62,31,37,0.035);
          display: flex;
          flex-direction: column;
          gap: 12px;
        }

        .audit-event-head {
          display: flex;
          justify-content:
            space-between;
          align-items:
            flex-start;
          gap: 16px;
          flex-wrap: wrap;
        }

        .audit-event-label {
          margin: 0;
          font-size: 15px;
          font-weight: 600;
          color:
            var(--foreground);
          line-height: 1.4;
        }

        .audit-event-desc {
          margin: 6px 0 0 0;
          font-size: 13px;
          color: var(--muted);
          line-height: 1.4;
        }

        .audit-event-message {
          margin: 6px 0 0 0;
          font-size: 13px;
          line-height: 1.4;
        }

        .audit-timestamp {
          flex-shrink: 0;
          font-size: 12px;
          color: var(--muted);
          white-space: nowrap;
        }

        .audit-actor {
          display: flex;
          gap: 6px;
          font-size: 12px;
          color: var(--muted);
        }

        .actor-label {
          font-weight: 500;
          color:
            var(--foreground);
        }

        .audit-details {
          margin-top: 8px;
          cursor: pointer;
        }

        .audit-details summary {
          font-size: 12px;
          color: var(--brand);
          font-weight: 500;
          user-select: none;
          padding: 4px;
          margin: -4px;
          border-radius: 4px;
          transition:
            background-color
            0.2s;
        }

        .audit-details summary:hover {
          background-color:
            var(--brand-soft);
        }

        .audit-metadata {
          margin-top: 12px;
          padding: 12px;
          background:
            rgba(0,0,0,0.02);
          border-radius: 6px;
          overflow-x: auto;
          font-size: 11px;
          line-height: 1.4;
          color: var(--muted);
        }

        .audit-metadata code {
          font-family:
            "Courier New",
            monospace;
          white-space: pre-wrap;
          word-break: break-word;
        }

        .audit-empty {
          padding: 40px 20px;
          text-align: center;
          color: var(--muted);
        }

        @media (
          max-width: 640px
        ) {
          .audit-event-row {
            gap: 12px;
          }

          .audit-marker {
            width: 36px;
            height: 36px;
          }

          .audit-content {
            padding:
              12px
              14px;
          }

          .audit-event-head {
            flex-direction:
              column;
          }

          .audit-timestamp {
            display: block;
            margin-top: 6px;
          }
        }
      `}</style>
    </div>
  );
}