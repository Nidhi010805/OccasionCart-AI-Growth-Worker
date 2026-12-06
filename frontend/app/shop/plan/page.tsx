"use client";

import Link from "next/link";
import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

import CompleteLook from "@/components/products/complete-look";
import { useShoppingStore } from "@/store/shopping-store";


function formatMoney(
  paise: number,
) {
  return new Intl.NumberFormat(
    "en-IN",
    {
      style: "currency",
      currency: "INR",
      maximumFractionDigits: 0,
    },
  ).format(
    Math.max(0, paise) / 100,
  );
}


export default function ShopPlanPage() {
  const plan =
    useShoppingStore(
      (state) => state.plan,
    );

  const cart =
    useShoppingStore(
      (state) => state.cart,
    );

  const intent =
    useShoppingStore(
      (state) => state.intent,
    );


  if (!plan) {
    return (
      <main className="page">
        <div className="shell">
          <section className="empty-state">
            <div className="empty-icon">
              <Sparkles size={24} />
            </div>

            <span className="eyebrow">
              Your AI stylist
            </span>

            <h1>
              No look yet
            </h1>

            <p>
              Every great outfit
              starts with an
              occasion. Tell
              OccasionCart what
              you&apos;re shopping
              for and your budget
              to get real catalog
              recommendations.
            </p>

            <Link
              href="/shop"
              className="primary-link"
            >
              <ArrowLeft size={16} />
              Build a look
            </Link>
          </section>
        </div>

        <style jsx>{`
          .page {
            min-height: 100vh;
            padding:
              48px 20px 80px;

            background:
              var(--background);
          }

          .shell {
            width: min(
              1180px,
              100%
            );

            margin: 0 auto;
          }

          .empty-state {
            max-width: 600px;

            margin:
              80px auto 0;

            padding:
              48px 28px;

            border: 1px solid
              var(--border);
            border-radius: 22px;

            text-align: center;

            background:
              var(--surface-strong);

            box-shadow:
              var(--shadow-soft);
          }

          .empty-icon {
            width: 50px;
            height: 50px;

            display: grid;
            place-items: center;

            margin:
              0 auto 18px;

            border-radius: 50%;

            color:
              var(--brand);

            background:
              var(--brand-soft);
          }

          .eyebrow {
            display: block;

            margin-bottom: 8px;

            color:
              var(--brand);

            font-size: 10px;
            font-weight: 800;
            letter-spacing:
              0.12em;
            text-transform:
              uppercase;
          }

          h1 {
            margin: 0;

            color:
              var(--foreground);

            font-family:
              Georgia,
              "Times New Roman",
              serif;

            font-size:
              clamp(
                34px,
                6vw,
                52px
              );

            font-weight: 600;
          }

          p {
            max-width: 470px;

            margin:
              14px auto 24px;

            color:
              var(--muted);

            font-size: 14px;
            line-height: 1.7;
          }

          :global(
              .primary-link
            ) {
            display: inline-flex;
            align-items: center;
            justify-content: center;

            gap: 8px;

            padding:
              12px 17px;

            border-radius: 11px;

            color: white;

            background:
              var(--brand);

            text-decoration: none;

            font-size: 12px;
            font-weight: 750;
          }
        `}</style>
      </main>
    );
  }


  const selectedCount =
    cart?.items.length ?? 0;

  const canContinue =
    Boolean(
      cart &&
        selectedCount > 0,
    );

  const budget =
    cart?.budget_paise ??
    plan.budget_paise ??
    intent?.budget_paise ??
    0;

  const currentTotal =
    cart?.total_paise ?? 0;


  return (
    <main className="page">
      <div className="shell">
        <nav className="top-nav">
          <Link
            href="/shop"
            className="back-link"
          >
            <ArrowLeft size={15} />
            Refine request
          </Link>

          <div className="safety-note">
            <ShieldCheck size={14} />
            Human approval required
          </div>
        </nav>


        <header className="hero">
          <div className="hero-copy">
            <span className="eyebrow">
              AI-curated from the
              live merchant catalog
            </span>

            <h1>
              Your occasion,
              <br />
              your final choice.
            </h1>

            <p>
              Browse matching
              options, choose the
              pieces you actually
              want, then review and
              approve the exact cart
              before payment.
            </p>
          </div>

          <div className="hero-stats">
            <div>
              <span>
                Budget
              </span>

              <strong>
                {formatMoney(
                  budget,
                )}
              </strong>
            </div>

            <div>
              <span>
                Selected
              </span>

              <strong>
                {selectedCount}
              </strong>
            </div>

            <div>
              <span>
                Current cart
              </span>

              <strong>
                {formatMoney(
                  currentTotal,
                )}
              </strong>
            </div>
          </div>
        </header>


        <section className="trust-strip">
          <div>
            <CheckCircle2
              size={15}
            />

            Real catalog products
          </div>

          <div>
            <CheckCircle2
              size={15}
            />

            Server-authoritative
            prices
          </div>

          <div>
            <CheckCircle2
              size={15}
            />

            Nothing auto-approved
          </div>
        </section>


        <section className="planner">
          <CompleteLook
            plan={plan}
          />
        </section>


        <section className="continue-card">
          <div>
            <span className="eyebrow">
              Next step
            </span>

            <h2>
              Review the exact
              products you selected
            </h2>

            <p>
              Recommendation is not
              consent. Approval
              happens only after
              you review the final
              cart and its current
              version.
            </p>
          </div>

          {canContinue ? (
            <Link
              href="/shop/cart"
              className="continue-button"
            >
              Review Cart
              <ArrowRight
                size={16}
              />
            </Link>
          ) : (
            <button
              type="button"
              className="continue-button disabled"
              disabled
            >
              Select a piece to
              continue
              <ArrowRight
                size={16}
              />
            </button>
          )}
        </section>
      </div>


      <style jsx>{`
        .page {
          min-height: 100vh;

          padding:
            30px 20px 90px;

          background:
            var(--background);
        }

        .shell {
          width: min(
            1240px,
            100%
          );

          margin: 0 auto;
        }

        .top-nav {
          display: flex;
          align-items: center;
          justify-content:
            space-between;

          gap: 20px;

          margin-bottom: 38px;
        }

        :global(
            .back-link
          ) {
          display: inline-flex;
          align-items: center;

          gap: 7px;

          color:
            var(--muted);

          text-decoration: none;

          font-size: 12px;
          font-weight: 700;
        }

        :global(
            .back-link:hover
          ) {
          color:
            var(--brand);
        }

        .safety-note {
          display: inline-flex;
          align-items: center;

          gap: 6px;

          padding:
            7px 10px;

          border: 1px solid
            var(--border);
          border-radius: 999px;

          color:
            var(--success);

          background:
            var(--surface-strong);

          font-size: 10px;
          font-weight: 750;
        }

        .hero {
          display: grid;

          grid-template-columns:
            minmax(
              0,
              1.35fr
            )
            minmax(
              300px,
              0.65fr
            );

          align-items: end;

          gap: 48px;

          padding-bottom: 32px;

          border-bottom:
            1px solid
            var(--border);
        }

        .eyebrow {
          display: block;

          margin-bottom: 9px;

          color:
            var(--brand);

          font-size: 10px;
          font-weight: 800;
          letter-spacing:
            0.12em;
          text-transform:
            uppercase;
        }

        .hero h1 {
          margin: 0;

          color:
            var(--foreground);

          font-family:
            Georgia,
            "Times New Roman",
            serif;

          font-size:
            clamp(
              40px,
              6vw,
              68px
            );

          line-height: 0.98;
          letter-spacing:
            -0.035em;

          font-weight: 500;
        }

        .hero-copy p {
          max-width: 620px;

          margin:
            20px 0 0;

          color:
            var(--muted);

          font-size: 14px;
          line-height: 1.7;
        }

        .hero-stats {
          display: grid;

          grid-template-columns:
            repeat(
              3,
              minmax(
                0,
                1fr
              )
            );

          border: 1px solid
            var(--border);
          border-radius: 16px;

          overflow: hidden;

          background:
            var(--surface-strong);

          box-shadow:
            var(--shadow-soft);
        }

        .hero-stats div {
          min-width: 0;

          padding:
            16px 13px;
        }

        .hero-stats div +
        div {
          border-left:
            1px solid
            var(--border);
        }

        .hero-stats span,
        .hero-stats strong {
          display: block;
        }

        .hero-stats span {
          margin-bottom: 5px;

          color:
            var(--muted);

          font-size: 9px;
          font-weight: 750;
          letter-spacing:
            0.08em;
          text-transform:
            uppercase;
        }

        .hero-stats strong {
          overflow: hidden;

          color:
            var(--foreground);

          font-family:
            Georgia,
            "Times New Roman",
            serif;

          font-size: 16px;

          text-overflow:
            ellipsis;
          white-space: nowrap;
        }

        .trust-strip {
          display: flex;
          align-items: center;
          justify-content:
            center;

          gap: 24px;

          margin:
            18px 0 42px;

          color:
            var(--muted);

          font-size: 10px;
          font-weight: 650;
        }

        .trust-strip div {
          display: flex;
          align-items: center;

          gap: 6px;
        }

        .trust-strip
          :global(svg) {
          color:
            var(--success);
        }

        .planner {
          min-width: 0;
        }

        .continue-card {
          display: flex;
          align-items: center;
          justify-content:
            space-between;

          gap: 32px;

          margin-top: 48px;
          padding: 24px;

          border: 1px solid
            rgba(
              91,
              15,
              34,
              0.2
            );

          border-radius: 18px;

          background:
            var(--surface-strong);

          box-shadow:
            var(--shadow-soft);
        }

        .continue-card h2 {
          margin: 0;

          color:
            var(--foreground);

          font-family:
            Georgia,
            "Times New Roman",
            serif;

          font-size: 24px;
          font-weight: 600;
        }

        .continue-card p {
          max-width: 650px;

          margin:
            8px 0 0;

          color:
            var(--muted);

          font-size: 12px;
          line-height: 1.6;
        }

        :global(
            .continue-button
          ) {
          min-width: 180px;

          display: inline-flex;
          align-items: center;
          justify-content:
            center;

          gap: 8px;

          flex-shrink: 0;

          padding:
            12px 16px;

          border: 1px solid
            var(--brand);
          border-radius: 11px;

          color: white;

          background:
            var(--brand);

          text-decoration: none;

          font-size: 12px;
          font-weight: 750;

          cursor: pointer;

          transition:
            background 150ms ease,
            transform 150ms ease,
            opacity 150ms ease;
        }

        :global(
            .continue-button:hover
          ) {
          background:
            var(--brand-hover);

          transform:
            translateY(-1px);
        }

        :global(
            .continue-button.disabled
          ) {
          border-color:
            var(--border);

          color:
            var(--muted);

          background:
            #eee7e4;

          cursor:
            not-allowed;

          opacity: 0.82;

          transform: none;
        }

        @media (
          max-width: 900px
        ) {
          .hero {
            grid-template-columns:
              minmax(
                0,
                1fr
              );
          }

          .hero-stats {
            max-width: 520px;
          }

          .continue-card {
            align-items:
              flex-start;
            flex-direction:
              column;
          }

          :global(
              .continue-button
            ) {
            width: 100%;
          }
        }

        @media (
          max-width: 600px
        ) {
          .page {
            padding:
              22px 14px
              70px;
          }

          .top-nav {
            align-items:
              flex-start;
            flex-direction:
              column;
          }

          .hero {
            gap: 28px;
          }

          .hero h1 {
            font-size: 42px;
          }

          .hero-stats {
            width: 100%;

            grid-template-columns:
              minmax(
                0,
                1fr
              );
          }

          .hero-stats div +
          div {
            border-left: 0;

            border-top:
              1px solid
              var(--border);
          }

          .trust-strip {
            align-items:
              flex-start;
            flex-direction:
              column;

            gap: 9px;
          }

          .continue-card {
            padding: 19px;
          }
        }
      `}</style>
    </main>
  );
}