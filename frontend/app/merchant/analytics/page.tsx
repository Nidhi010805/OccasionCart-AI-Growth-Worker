"use client";

import {
  useEffect,
  useMemo,
  useState,
} from "react";

import {
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  CreditCard,
  IndianRupee,
  LoaderCircle,
  RefreshCcw,
  ShieldCheck,
  ShoppingBag,
  Sparkles,
  TrendingUp,
  Users,
} from "lucide-react";

import {
  getMerchantAnalytics,
} from "@/lib/api/analytics";

import type {
  CategoryPerformance,
  MerchantAnalytics,
  RecentOrder,
  RecentSession,
  TopOccasion,
} from "@/lib/types/analytics";

import {
  formatINR,
} from "@/lib/utils/currency";


export default function AnalyticsPage() {
  const [
    data,
    setData,
  ] = useState<MerchantAnalytics | null>(
    null
  );

  const [
    loading,
    setLoading,
  ] = useState(true);

  const [
    error,
    setError,
  ] = useState<string | null>(
    null
  );


  async function loadAnalytics() {
    setLoading(true);

    try {
      const result =
        await getMerchantAnalytics(10);

      setData(result);
      setError(null);
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "Unable to load analytics."
      );
    } finally {
      setLoading(false);
    }
  }


  useEffect(() => {
    void loadAnalytics();
  }, []);


  const maxCategoryRevenue =
    useMemo(() => {
      if (
        !data
          ?.category_performance
          ?.length
      ) {
        return 1;
      }

      return Math.max(
        ...data.category_performance.map(
          (item) =>
            Number(
              item.revenue_paise ?? 0
            )
        ),
        1
      );
    }, [data]);


  const maxOccasionSessions =
    useMemo(() => {
      if (
        !data
          ?.top_occasions
          ?.length
      ) {
        return 1;
      }

      return Math.max(
        ...data.top_occasions.map(
          (item) =>
            Number(
              item.sessions ?? 0
            )
        ),
        1
      );
    }, [data]);


  if (loading) {
    return (
      <main className="analytics-state">
        <LoaderCircle
          size={30}
          className="analytics-spin"
        />

        <strong>
          Loading analytics...
        </strong>

        <AnalyticsStyles />
      </main>
    );
  }


  if (!data) {
    return (
      <main className="analytics-state">
        <AlertTriangle size={30} />

        <strong>
          {error ??
            "Unable to load analytics."}
        </strong>

        <button
          className="analytics-primary-button"
          onClick={() => {
            void loadAnalytics();
          }}
        >
          Try Again
        </button>

        <AnalyticsStyles />
      </main>
    );
  }


  const {
    overview,
    business_impact,
    recent_orders,
    recent_sessions,
    category_performance,
    top_occasions,
  } = data;


  const conversion =
    Number(
      overview
        .checkout_conversion_rate ??
        0
    );


  const paidRate =
    Number(
      overview.total_orders ?? 0
    ) > 0
      ? Math.round(
          (
            Number(
              overview.paid_orders ??
                0
            ) /
            Number(
              overview.total_orders ||
                1
            )
          ) * 100
        )
      : 0;


  return (
    <main className="analytics-page">
      <div className="analytics-container">

        {/* HEADER */}

        <header className="analytics-header">
          <div>
            <span className="analytics-eyebrow">
              ANALYTICS
            </span>

            <h1>
              Performance Analytics
            </h1>

            <p>
              Verified merchant revenue,
              AI-assisted cart growth,
              recovery and checkout
              performance from authoritative
              commerce events.
            </p>
          </div>

          <button
            className="analytics-refresh"
            onClick={() => {
              void loadAnalytics();
            }}
          >
            <RefreshCcw size={15} />

            Refresh
          </button>
        </header>


        {/* BUSINESS IMPACT */}

        <section className="impact-section">
          <div className="impact-heading">
            <div>
              <span>
                AI GROWTH & REVENUE
              </span>

              <h2>
                AI Growth Impact
              </h2>

              <p>
                Measured revenue impact from
                customer-approved AI cross-sells,
                cart approvals and successful
                recovery events — no estimated
                uplift.
              </p>
            </div>

            <div className="impact-proof">
              <ShieldCheck size={17} />

              Audit-backed metrics
            </div>
          </div>


          <div className="impact-grid">

            <ImpactCard
              label="Approved Cart Value"
              value={formatINR(
                business_impact
                  .approved_cart_value_paise
              )}
              helper={
                `${business_impact.approved_cart_count} currently valid approved carts`
              }
              icon={
                <CheckCircle2
                  size={18}
                />
              }
            />


            <ImpactCard
              label="Avg. Approved Cart"
              value={formatINR(
                business_impact
                  .average_approved_cart_value_paise
              )}
              helper={
                "Average exact customer-approved cart value"
              }
              icon={
                <ShoppingBag
                  size={18}
                />
              }
            />


            <ImpactCard
              label="AI-Driven Revenue Added"
              value={formatINR(
                business_impact
                  .cross_sell_added_value_paise
              )}
              helper={
                `${business_impact.cross_sell_accepted_count} customer-approved AI cross-sells`
              }
              icon={
                <Sparkles
                  size={18}
                />
              }
              emphasized
            />


            <ImpactCard
              label="Cross-Sell Acceptance"
              value={`${Number(
                business_impact
                  .cross_sell_acceptance_rate ??
                  0
              ).toFixed(1)}%`}
              helper={
                `${business_impact.cross_sell_accepted_count} accepted / ${business_impact.cross_sell_offered_count} offered options`
              }
              icon={
                <TrendingUp
                  size={18}
                />
              }
            />


            <ImpactCard
              label="Recovered Cart Value"
              value={formatINR(
                business_impact
                  .recovered_cart_value_paise
              )}
              helper={
                `${business_impact.successful_recoveries} successfully recovered sessions`
              }
              icon={
                <RefreshCcw
                  size={18}
                />
              }
            />


            <ImpactCard
              label="Approval Invalidations"
              value={String(
                business_impact
                  .approval_invalidated_count
              )}
              helper={
                "Changed carts that required fresh customer consent"
              }
              icon={
                <ShieldCheck
                  size={18}
                />
              }
            />

          </div>
        </section>


        {/* PRIMARY KPIs */}

        <section className="analytics-kpis">

          <AnalyticsCard
            label="Verified Revenue"
            value={formatINR(
              overview
                .total_revenue_paise
            )}
            helper="Paid orders only"
            icon={
              <IndianRupee
                size={18}
              />
            }
          />


          <AnalyticsCard
            label="Shopping Sessions"
            value={String(
              overview.total_sessions
            )}
            helper={
              "Total AI shopping sessions"
            }
            icon={
              <Users size={18} />
            }
          />


          <AnalyticsCard
            label="Paid Orders"
            value={String(
              overview.paid_orders
            )}
            helper={
              `${overview.total_orders} total orders`
            }
            icon={
              <CreditCard
                size={18}
              />
            }
          />


          <AnalyticsCard
            label="Order Payment Rate"
            value={`${paidRate}%`}
            helper={
              "Paid / all created orders"
            }
            icon={
              <TrendingUp
                size={18}
              />
            }
          />

        </section>


        {/* CHECKOUT */}

        <section className="analytics-main-grid">

          <article className="analytics-panel">
            <PanelHeading
              eyebrow="CONVERSION"
              title="Checkout Performance"
              icon={
                <BarChart3
                  size={20}
                />
              }
            />


            <div className="analytics-funnel">

              <FunnelRow
                label="Shopping Sessions"
                value={
                  overview.total_sessions
                }
                max={
                  overview.total_sessions
                }
              />


              <FunnelRow
                label="Carts Created"
                value={
                  overview.total_carts
                }
                max={
                  overview.total_sessions
                }
              />


              <FunnelRow
                label="Orders"
                value={
                  overview.total_orders
                }
                max={
                  overview.total_sessions
                }
              />


              <FunnelRow
                label="Paid Orders"
                value={
                  overview.paid_orders
                }
                max={
                  overview.total_sessions
                }
              />

            </div>


            <div className="analytics-conversion-footer">

              <MetricMini
                label="Checkout conversion"
                value={`${conversion}%`}
              />

              <MetricMini
                label="Order payment success"
                value={`${paidRate}%`}
              />

            </div>
          </article>


          <article className="analytics-panel">
            <PanelHeading
              eyebrow="HEALTH"
              title="Checkout Health"
            />


            <div className="analytics-health-list">

              <HealthItem
                label="Checkout Blocks"
                value={
                  overview
                    .checkout_blocked_count
                }
                icon={
                  <AlertTriangle
                    size={17}
                  />
                }
              />


              <HealthItem
                label="Recovery Required"
                value={
                  overview
                    .recovery_required_count
                }
                icon={
                  <RefreshCcw
                    size={17}
                  />
                }
              />


              <HealthItem
                label="Payment Failures"
                value={
                  overview
                    .payment_failed_count
                }
                icon={
                  <CreditCard
                    size={17}
                  />
                }
              />


              <HealthItem
                label="Average Paid Order"
                value={formatINR(
                  overview
                    .average_order_value_paise
                )}
                icon={
                  <ShoppingBag
                    size={17}
                  />
                }
              />

            </div>
          </article>

        </section>


        {/* OCCASIONS + CATEGORIES */}

        <section className="analytics-split-grid">

          <article className="analytics-panel">
            <PanelHeading
              eyebrow="DEMAND"
              title="Top Occasions"
            />


            {top_occasions.length ? (
              <div className="rank-list">

                {top_occasions.map(
                  (
                    item: TopOccasion,
                    index: number
                  ) => {
                    const width =
                      Math.max(
                        7,
                        Math.min(
                          100,
                          (
                            item.sessions /
                            maxOccasionSessions
                          ) * 100
                        )
                      );

                    return (
                      <div
                        className="rank-row"
                        key={
                          `${item.occasion}-${index}`
                        }
                      >
                        <div className="rank-copy">
                          <strong>
                            {item.occasion}
                          </strong>

                          <span>
                            {item.sessions}{" "}
                            sessions
                          </span>
                        </div>

                        <div className="rank-track">
                          <div
                            className="rank-fill"
                            style={{
                              width:
                                `${width}%`,
                            }}
                          />
                        </div>
                      </div>
                    );
                  }
                )}

              </div>
            ) : (
              <EmptyState
                text={
                  "No occasion data yet."
                }
              />
            )}
          </article>


          <article className="analytics-panel">
            <PanelHeading
              eyebrow="CATEGORY PERFORMANCE"
              title="Paid Cart Categories"
            />


            {category_performance.length ? (
              <div className="category-list">

                {category_performance.map(
                  (
                    item:
                      CategoryPerformance,
                    index: number
                  ) => {
                    const width =
                      Math.max(
                        7,
                        Math.min(
                          100,
                          (
                            item.revenue_paise /
                            maxCategoryRevenue
                          ) * 100
                        )
                      );

                    return (
                      <div
                        className="category-row"
                        key={
                          `${item.category}-${index}`
                        }
                      >
                        <div className="category-top">
                          <div>
                            <strong>
                              {prettyLabel(
                                item.category
                              )}
                            </strong>

                            <span>
                              {item.quantity}{" "}
                              items
                            </span>
                          </div>

                          <strong>
                            {formatINR(
                              item
                                .revenue_paise
                            )}
                          </strong>
                        </div>

                        <div className="category-track">
                          <div
                            className="category-fill"
                            style={{
                              width:
                                `${width}%`,
                            }}
                          />
                        </div>
                      </div>
                    );
                  }
                )}

              </div>
            ) : (
              <EmptyState
                text={
                  "No paid category analytics yet."
                }
              />
            )}
          </article>

        </section>


        {/* RECENT TABLES */}

        <section className="analytics-bottom-grid">

          <article className="analytics-panel">
            <PanelHeading
              eyebrow="RECENT ACTIVITY"
              title="Shopping Sessions"
            />


            {recent_sessions.length ? (
              <div className="analytics-table-wrap">

                <table className="analytics-table">
                  <thead>
                    <tr>
                      <th>
                        Session
                      </th>

                      <th>
                        Occasion
                      </th>

                      <th>
                        Status
                      </th>
                    </tr>
                  </thead>

                  <tbody>
                    {recent_sessions
                      .slice(0, 6)
                      .map(
                        (
                          session:
                            RecentSession
                        ) => (
                          <tr
                            key={
                              session
                                .session_id
                            }
                          >
                            <td>
                              <span className="mono-id">
                                {shortId(
                                  session
                                    .session_id
                                )}
                              </span>
                            </td>

                            <td>
                              {session
                                .occasion ??
                                "—"}
                            </td>

                            <td>
                              <StatusPill
                                value={
                                  session
                                    .status
                                }
                              />
                            </td>
                          </tr>
                        )
                      )}
                  </tbody>
                </table>

              </div>
            ) : (
              <EmptyState
                text={
                  "No recent sessions."
                }
              />
            )}
          </article>


          <article className="analytics-panel">
            <PanelHeading
              eyebrow="ORDERS"
              title="Recent Orders"
            />


            {recent_orders.length ? (
              <div className="analytics-table-wrap">

                <table className="analytics-table">
                  <thead>
                    <tr>
                      <th>
                        Order
                      </th>

                      <th>
                        Status
                      </th>

                      <th>
                        Total
                      </th>
                    </tr>
                  </thead>

                  <tbody>
                    {recent_orders
                      .slice(0, 6)
                      .map(
                        (
                          order:
                            RecentOrder
                        ) => (
                          <tr
                            key={
                              order.order_id
                            }
                          >
                            <td>
                              <span className="mono-id">
                                {shortId(
                                  order
                                    .order_id
                                )}
                              </span>
                            </td>

                            <td>
                              <StatusPill
                                value={
                                  order.status
                                }
                              />
                            </td>

                            <td>
                              {formatINR(
                                order
                                  .amount_paise
                              )}
                            </td>
                          </tr>
                        )
                      )}
                  </tbody>
                </table>

              </div>
            ) : (
              <EmptyState
                text={
                  "No recent orders."
                }
              />
            )}
          </article>

        </section>

      </div>

      <AnalyticsStyles />
    </main>
  );
}


function ImpactCard({
  label,
  value,
  helper,
  icon,
  emphasized = false,
}: {
  label: string;
  value: string;
  helper: string;
  icon: React.ReactNode;
  emphasized?: boolean;
}) {
  return (
    <article
      className={
        emphasized
          ? "impact-card impact-card-emphasized"
          : "impact-card"
      }
    >
      <div className="impact-card-top">
        <div className="impact-icon">
          {icon}
        </div>

        <span>
          {label}
        </span>
      </div>

      <strong>
        {value}
      </strong>

      <small>
        {helper}
      </small>
    </article>
  );
}


function AnalyticsCard({
  label,
  value,
  helper,
  icon,
}: {
  label: string;
  value: string;
  helper: string;
  icon: React.ReactNode;
}) {
  return (
    <article className="analytics-card">
      <div className="analytics-card-icon">
        {icon}
      </div>

      <span>
        {label}
      </span>

      <strong>
        {value}
      </strong>

      <small>
        {helper}
      </small>
    </article>
  );
}


function PanelHeading({
  eyebrow,
  title,
  icon,
}: {
  eyebrow: string;
  title: string;
  icon?: React.ReactNode;
}) {
  return (
    <div className="analytics-panel-heading">
      <div>
        <span>
          {eyebrow}
        </span>

        <h2>
          {title}
        </h2>
      </div>

      {icon}
    </div>
  );
}


function MetricMini({
  label,
  value,
}: {
  label: string;
  value: string;
}) {
  return (
    <div>
      <small>
        {label}
      </small>

      <strong>
        {value}
      </strong>
    </div>
  );
}


function FunnelRow({
  label,
  value,
  max,
}: {
  label: string;
  value: number;
  max: number;
}) {
  const width =
    max > 0
      ? Math.max(
          4,
          Math.min(
            100,
            (
              Number(value) /
              Number(max)
            ) * 100
          )
        )
      : 4;

  return (
    <div className="analytics-funnel-row">
      <div className="analytics-funnel-label">
        <span>
          {label}
        </span>

        <strong>
          {value}
        </strong>
      </div>

      <div className="analytics-funnel-track">
        <div
          className="analytics-funnel-fill"
          style={{
            width: `${width}%`,
          }}
        />
      </div>
    </div>
  );
}


function HealthItem({
  label,
  value,
  icon,
}: {
  label: string;
  value: React.ReactNode;
  icon: React.ReactNode;
}) {
  return (
    <div className="analytics-health-item">
      <div className="analytics-health-icon">
        {icon}
      </div>

      <div>
        <span>
          {label}
        </span>

        <strong>
          {value}
        </strong>
      </div>
    </div>
  );
}


function StatusPill({
  value,
}: {
  value: string;
}) {
  return (
    <span className="analytics-status">
      {prettyLabel(value)}
    </span>
  );
}


function EmptyState({
  text,
}: {
  text: string;
}) {
  return (
    <p className="analytics-empty">
      {text}
    </p>
  );
}


function prettyLabel(
  value: string
) {
  return value
    .replaceAll("_", " ")
    .toLowerCase()
    .replace(
      /\b\w/g,
      (letter) =>
        letter.toUpperCase()
    );
}


function shortId(
  value: string
) {
  return value.length > 12
    ? `${value.slice(0, 8)}…`
    : value;
}


function AnalyticsStyles() {
  return (
    <style jsx global>{`
      .analytics-page {
        min-height: 100vh;
        padding: 42px 38px 90px;
        background: #fbf8f6;
      }

      .analytics-container {
        width: 100%;
        max-width: 1180px;
        margin: 0 auto;
      }

      .analytics-header {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        gap: 24px;
        margin-bottom: 26px;
      }

      .analytics-eyebrow,
      .analytics-panel-heading span,
      .impact-heading > div > span {
        display: block;
        margin-bottom: 7px;
        color: var(--muted);
        font-size: 10px;
        font-weight: 800;
        letter-spacing: 0.13em;
      }

      .analytics-header h1 {
        margin: 0;
        color: #541023;
        font-family:
          Georgia,
          "Times New Roman",
          serif;
        font-size:
          clamp(34px, 4vw, 45px);
        letter-spacing: -0.035em;
      }

      .analytics-header p,
      .impact-heading p {
        max-width: 650px;
        margin: 10px 0 0;
        color: var(--muted);
        font-size: 13px;
        line-height: 1.65;
      }

      .analytics-refresh,
      .analytics-primary-button {
        min-height: 40px;
        padding: 0 15px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: 8px;
        border: 1px solid
          var(--border);
        border-radius: 9px;
        background: white;
        color: var(--brand);
        cursor: pointer;
        font-weight: 700;
      }

      .analytics-primary-button {
        background: var(--brand);
        color: white;
      }

      .impact-section {
        padding: 24px;
        border: 1px solid #e4d2d6;
        border-radius: 18px;
        background:
          linear-gradient(
            135deg,
            #fffdfb 0%,
            #fbf1f3 100%
          );
        box-shadow:
          var(--shadow-soft);
      }

      .impact-heading {
        display: flex;
        justify-content:
          space-between;
        align-items: flex-start;
        gap: 18px;
        margin-bottom: 20px;
      }

      .impact-heading h2 {
        margin: 0;
        color: #541023;
        font-family:
          Georgia,
          "Times New Roman",
          serif;
        font-size: 27px;
      }

      .impact-proof {
        flex-shrink: 0;
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 9px 11px;
        border: 1px solid
          #dfc7cd;
        border-radius: 999px;
        background:
          rgba(
            255,
            255,
            255,
            0.72
          );
        color: var(--brand);
        font-size: 10px;
        font-weight: 800;
      }

      .impact-grid {
        display: grid;
        grid-template-columns:
          repeat(
            3,
            minmax(0, 1fr)
          );
        gap: 12px;
      }

      .impact-card {
        min-width: 0;
        padding: 17px;
        border: 1px solid
          var(--border);
        border-radius: 13px;
        background:
          rgba(
            255,
            255,
            255,
            0.82
          );
      }

      .impact-card-emphasized {
        border-color: #d7b0ba;
        background: #fff9fa;
      }

      .impact-card-top {
        display: flex;
        align-items: center;
        gap: 9px;
        color: var(--muted);
        font-size: 10px;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.04em;
      }

      .impact-icon {
        width: 31px;
        height: 31px;
        display: grid;
        place-items: center;
        flex-shrink: 0;
        border-radius: 9px;
        background:
          var(--brand-soft);
        color: var(--brand);
      }

      .impact-card > strong {
        display: block;
        margin-top: 17px;
        color: #541023;
        font-family:
          Georgia,
          "Times New Roman",
          serif;
        font-size: 27px;
        overflow-wrap: anywhere;
      }

      .impact-card > small {
        display: block;
        margin-top: 5px;
        color: var(--muted);
        font-size: 10px;
        line-height: 1.45;
      }

      .analytics-kpis {
        display: grid;
        grid-template-columns:
          repeat(
            4,
            minmax(0, 1fr)
          );
        gap: 14px;
        margin-top: 20px;
      }

      .analytics-card,
      .analytics-panel {
        border: 1px solid
          var(--border);
        border-radius: 14px;
        background: #fffdfb;
        box-shadow:
          0 8px 22px
          rgba(
            85,
            16,
            35,
            0.035
          );
      }

      .analytics-card {
        position: relative;
        padding: 20px;
      }

      .analytics-card-icon {
        width: 36px;
        height: 36px;
        display: grid;
        place-items: center;
        margin-bottom: 22px;
        border-radius: 10px;
        background:
          var(--brand-soft);
        color: var(--brand);
      }

      .analytics-card > span {
        display: block;
        color: var(--muted);
        font-size: 11px;
        font-weight: 700;
      }

      .analytics-card > strong {
        display: block;
        margin-top: 7px;
        color: #541023;
        font-family:
          Georgia,
          "Times New Roman",
          serif;
        font-size: 29px;
      }

      .analytics-card > small {
        display: block;
        margin-top: 5px;
        color: var(--muted);
        font-size: 10px;
      }

      .analytics-main-grid {
        display: grid;
        grid-template-columns:
          minmax(0, 1.4fr)
          minmax(300px, 0.6fr);
        gap: 18px;
        margin-top: 20px;
      }

      .analytics-split-grid,
      .analytics-bottom-grid {
        display: grid;
        grid-template-columns:
          repeat(
            2,
            minmax(0, 1fr)
          );
        gap: 18px;
        margin-top: 18px;
      }

      .analytics-panel {
        min-width: 0;
        padding: 22px;
      }

      .analytics-panel-heading {
        display: flex;
        justify-content:
          space-between;
        align-items: flex-start;
        gap: 12px;
        margin-bottom: 22px;
        color: var(--brand);
      }

      .analytics-panel-heading h2 {
        margin: 0;
        color: #541023;
        font-size: 21px;
      }

      .analytics-funnel {
        display: grid;
        gap: 17px;
      }

      .analytics-funnel-label {
        display: flex;
        justify-content:
          space-between;
        align-items: center;
        margin-bottom: 7px;
        color: var(--muted);
        font-size: 11px;
      }

      .analytics-funnel-label strong {
        color: #541023;
      }

      .analytics-funnel-track,
      .category-track,
      .rank-track {
        height: 10px;
        overflow: hidden;
        border-radius: 999px;
        background: #f0e7e9;
      }

      .analytics-funnel-fill,
      .category-fill,
      .rank-fill {
        height: 100%;
        border-radius: inherit;
        background: #6f263c;
      }

      .analytics-conversion-footer {
        display: grid;
        grid-template-columns:
          repeat(
            2,
            minmax(0, 1fr)
          );
        gap: 12px;
        margin-top: 24px;
        padding-top: 18px;
        border-top: 1px solid
          var(--border);
      }

      .analytics-conversion-footer div {
        padding: 13px;
        border-radius: 10px;
        background: #fbf7f4;
      }

      .analytics-conversion-footer small {
        display: block;
        color: var(--muted);
        font-size: 10px;
      }

      .analytics-conversion-footer strong {
        display: block;
        margin-top: 5px;
        color: #541023;
        font-size: 22px;
      }

      .analytics-health-list {
        display: grid;
        gap: 11px;
      }

      .analytics-health-item {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 14px;
        border: 1px solid
          var(--border);
        border-radius: 10px;
      }

      .analytics-health-icon {
        width: 35px;
        height: 35px;
        display: grid;
        place-items: center;
        flex-shrink: 0;
        border-radius: 9px;
        background:
          var(--brand-soft);
        color: var(--brand);
      }

      .analytics-health-item span {
        display: block;
        color: var(--muted);
        font-size: 10px;
      }

      .analytics-health-item strong {
        display: block;
        margin-top: 3px;
        color: #541023;
        font-size: 15px;
      }

      .rank-list,
      .category-list {
        display: grid;
        gap: 15px;
      }

      .rank-row,
      .category-row {
        display: grid;
        gap: 8px;
      }

      .rank-copy,
      .category-top {
        display: flex;
        justify-content:
          space-between;
        align-items: center;
        gap: 14px;
      }

      .rank-copy strong,
      .category-top strong {
        color: #541023;
        font-size: 12px;
      }

      .rank-copy span,
      .category-top span {
        color: var(--muted);
        font-size: 10px;
      }

      .category-top > div {
        display: grid;
        gap: 3px;
      }

      .analytics-table-wrap {
        overflow-x: auto;
      }

      .analytics-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 11px;
      }

      .analytics-table th {
        padding: 10px 8px;
        text-align: left;
        color: var(--muted);
        border-bottom: 1px solid
          var(--border);
        font-size: 9px;
        text-transform: uppercase;
        letter-spacing: 0.08em;
      }

      .analytics-table td {
        padding: 12px 8px;
        border-bottom: 1px solid
          var(--border);
        color: #541023;
        vertical-align: middle;
      }

      .analytics-status {
        display: inline-flex;
        padding: 5px 8px;
        border-radius: 999px;
        background:
          var(--brand-soft);
        color: var(--brand);
        font-size: 9px;
        font-weight: 700;
        white-space: nowrap;
      }

      .mono-id {
        font-family:
          ui-monospace,
          SFMono-Regular,
          Menlo,
          Monaco,
          Consolas,
          monospace;
        font-size: 10px;
      }

      .analytics-empty {
        margin: 0;
        padding: 16px 0;
        color: var(--muted);
        font-size: 12px;
      }

      .analytics-state {
        min-height: 650px;
        display: grid;
        place-items: center;
        align-content: center;
        gap: 14px;
        background: #fbf8f6;
      }

      .analytics-spin {
        animation:
          analytics-spin
          0.9s linear infinite;
      }

      @keyframes analytics-spin {
        to {
          transform:
            rotate(360deg);
        }
      }

      @media (
        max-width: 1050px
      ) {
        .impact-grid {
          grid-template-columns:
            repeat(
              2,
              minmax(0, 1fr)
            );
        }

        .analytics-kpis {
          grid-template-columns:
            repeat(
              2,
              minmax(0, 1fr)
            );
        }

        .analytics-main-grid {
          grid-template-columns:
            1fr;
        }
      }

      @media (
        max-width: 760px
      ) {
        .analytics-page {
          padding:
            28px 18px 70px;
        }

        .analytics-header,
        .impact-heading {
          flex-direction: column;
        }

        .impact-proof {
          align-self: flex-start;
        }

        .analytics-split-grid,
        .analytics-bottom-grid {
          grid-template-columns:
            1fr;
        }
      }

      @media (
        max-width: 520px
      ) {
        .impact-section {
          padding: 18px;
        }

        .impact-grid,
        .analytics-kpis {
          grid-template-columns:
            1fr;
        }

        .impact-heading h2 {
          font-size: 24px;
        }

        .impact-card > strong {
          font-size: 25px;
        }

        .analytics-conversion-footer {
          grid-template-columns:
            1fr;
        }
      }
    `}</style>
  );
}