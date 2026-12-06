"use client";

import {
  useEffect,
  useState,
} from "react";

import {
  AlertTriangle,
  CreditCard,
  IndianRupee,
  LoaderCircle,
  RefreshCcw,
  TrendingUp,
  Users,
} from "lucide-react";

import {
  MetricCard,
} from "@/components/merchant/metric-card";

import {
  RecentSessions,
} from "@/components/merchant/recent-sessions";

import {
  RecentOrders,
} from "@/components/merchant/recent-orders";

import {
  CategoryPerformanceList,
} from "@/components/merchant/category-performance";

import {
  getMerchantAnalytics,
} from "@/lib/api/analytics";

import type {
  MerchantAnalytics,
} from "@/lib/types/analytics";

import {
  formatINR,
} from "@/lib/utils/currency";

export default function MerchantPage() {
  const [
    data,
    setData,
  ] =
    useState<MerchantAnalytics | null>(
      null
    );

  const [
    loading,
    setLoading,
  ] = useState(true);

  const [
    error,
    setError,
  ] =
    useState<string | null>(
      null
    );

  useEffect(() => {
    async function loadInitialAnalytics() {
      try {
        const result =
          await getMerchantAnalytics(
            10
          );

        setData(result);
        setError(null);
      } catch (
        requestError
      ) {
        setError(
          requestError instanceof Error
            ? requestError.message
            : "Unable to load analytics."
        );
      } finally {
        setLoading(false);
      }
    }

    void loadInitialAnalytics();
  }, []);

  async function loadAnalytics() {
    setLoading(true);

    try {
      const result =
        await getMerchantAnalytics(
          10
        );

      setData(result);
      setError(null);
    } catch (
      requestError
    ) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "Unable to load analytics."
      );
    } finally {
      setLoading(false);
    }
  }

  if (loading) {
    return (
      <main className="merchant-loading">
        <LoaderCircle
          size={30}
          className="merchant-spin"
        />

        <strong>
          Loading merchant analytics...
        </strong>

        <MerchantPageStyles />
      </main>
    );
  }

  if (!data) {
    return (
      <main className="merchant-loading">
        <AlertTriangle
          size={28}
        />

        <strong>
          {error ??
            "Unable to load dashboard."}
        </strong>

        <button
          className="oc-button-primary"
          onClick={() => {
            void loadAnalytics();
          }}
        >
          Try Again
        </button>

        <MerchantPageStyles />
      </main>
    );
  }

  const {
    overview,
    recent_orders,
    recent_sessions,
    category_performance,
  } = data;

  return (
    <main className="merchant-page">
      <div className="oc-container">
        <header className="merchant-header">
          <div>
            <div className="merchant-eyebrow">
              OVERVIEW
            </div>

            <h1>
              Commerce Overview
            </h1>

            <p>
              Manage agentic commerce
              performance across shopping
              sessions, carts, recoveries
              and verified payments.
            </p>
          </div>

          <button
            className="merchant-date-filter"
            onClick={() => {
              void loadAnalytics();
            }}
          >
            Last 30 Days
          </button>
        </header>

        <section className="merchant-metrics merchant-primary-metrics">
          <MetricCard
            label="Shopping Sessions"
            value={String(
              overview.total_sessions
            )}
            helper="AI shopping sessions"
            icon={
              <Users size={17} />
            }
          />

          <MetricCard
            label="Average Cart Value"
            value={formatINR(
              overview.average_order_value_paise
            )}
            helper={`${overview.total_carts} carts created`}
            icon={
              <IndianRupee
                size={17}
              />
            }
          />

          <MetricCard
            label="Paid Orders"
            value={String(
              overview.paid_orders
            )}
            helper={`${overview.total_orders} checkout orders`}
            icon={
              <CreditCard
                size={17}
              />
            }
          />

          <MetricCard
            label="Conversion"
            value={`${overview.checkout_conversion_rate}%`}
            helper="Successful checkout rate"
            icon={
              <TrendingUp
                size={17}
              />
            }
          />
        </section>

        <section className="merchant-secondary-metrics">
          <MetricCard
            label="Revenue"
            value={formatINR(
              overview.total_revenue_paise
            )}
            helper="Verified revenue"
            icon={
              <IndianRupee
                size={17}
              />
            }
          />

          <MetricCard
            label="Checkout Blocks"
            value={String(
              overview.checkout_blocked_count
            )}
            helper="Safety interventions"
            icon={
              <AlertTriangle
                size={17}
              />
            }
          />

          <MetricCard
            label="Recoveries"
            value={String(
              overview.recovery_required_count
            )}
            helper="Stock / price changes"
            icon={
              <RefreshCcw
                size={17}
              />
            }
          />

          <MetricCard
            label="Payment Failures"
            value={String(
              overview.payment_failed_count
            )}
            helper="Failed payment attempts"
            icon={
              <CreditCard
                size={17}
              />
            }
          />
        </section>

        <section className="merchant-component-grid">
          <RecentSessions
            sessions={
              recent_sessions
            }
          />

          <CategoryPerformanceList
            items={
              category_performance
            }
          />
        </section>

        <section className="merchant-orders-section">
          <RecentOrders
            orders={
              recent_orders
            }
          />
        </section>
      </div>

      <MerchantPageStyles />
    </main>
  );
}

function MerchantPageStyles() {
  return (
    <style jsx global>{`
      .merchant-page {
        min-height: 100vh;
        padding: 42px 38px 90px;
        background: #fbf8f6;
      }

      .merchant-page > .oc-container {
        width: 100%;
        max-width: 1180px;
      }

      .merchant-header {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 25px;
        margin-bottom: 28px;
      }

      .merchant-eyebrow {
        margin-bottom: 8px;

        color: var(--muted);

        font-size: 10px;
        font-weight: 800;

        letter-spacing: 0.13em;
      }

      .merchant-header h1 {
        margin: 0;

        font-size: clamp(
          34px,
          4vw,
          45px
        );

        letter-spacing: -0.035em;

        color: #541023;
      }

      .merchant-header p {
        max-width: 560px;

        margin: 9px 0 0;

        color: var(--muted);

        font-size: 13px;
        line-height: 1.6;
      }

      .merchant-date-filter {
        flex-shrink: 0;

        padding: 10px 14px;

        border:
          1px solid
          var(--border);

        border-radius: 8px;

        background: white;

        color: var(--muted);

        cursor: pointer;

        font-size: 11px;

        transition:
          border-color 160ms ease,
          color 160ms ease,
          background 160ms ease;
      }

      .merchant-date-filter:hover {
        border-color:
          var(--brand);

        color:
          var(--brand);

        background:
          var(--brand-soft);
      }

      .merchant-metrics,
      .merchant-secondary-metrics {
        display: grid;

        grid-template-columns:
          repeat(
            4,
            minmax(0, 1fr)
          );

        gap: 14px;
      }

      .merchant-secondary-metrics {
        margin-top: 14px;
      }

      .merchant-component-grid {
        display: grid;

        grid-template-columns:
          minmax(0, 1.35fr)
          minmax(280px, 0.65fr);

        gap: 18px;

        margin-top: 25px;

        align-items: start;
      }

      .merchant-orders-section {
        margin-top: 18px;
      }

      .merchant-loading {
        min-height: 650px;

        display: grid;
        place-items: center;
        align-content: center;

        gap: 14px;
        padding: 30px;
      }

      .merchant-spin {
        animation:
          merchant-spin
          0.9s linear infinite;
      }

      @keyframes merchant-spin {
        to {
          transform:
            rotate(360deg);
        }
      }

      @media (
        max-width: 1100px
      ) {
        .merchant-page {
          padding:
            36px 28px 80px;
        }

        .merchant-metrics,
        .merchant-secondary-metrics {
          grid-template-columns:
            repeat(
              2,
              minmax(0, 1fr)
            );
        }
      }

      @media (
        max-width: 850px
      ) {
        .merchant-page {
          padding:
            30px 22px 75px;
        }

        .merchant-component-grid {
          grid-template-columns:
            1fr;
        }
      }

      @media (
        max-width: 650px
      ) {
        .merchant-page {
          padding:
            25px 14px 70px;
        }

        .merchant-header {
          flex-direction:
            column;

          gap: 18px;
        }

        .merchant-header h1 {
          font-size: 36px;
        }

        .merchant-date-filter {
          align-self:
            flex-start;
        }

        .merchant-metrics,
        .merchant-secondary-metrics {
          grid-template-columns:
            1fr;
        }
      }
    `}</style>
  );
}