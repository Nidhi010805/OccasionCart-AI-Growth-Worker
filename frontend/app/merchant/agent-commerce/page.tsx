"use client";

import {
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import {
  AlertTriangle,
  ArrowRight,
  Bot,
  Check,
  CheckCircle2,
  ChevronDown,
  CircleDollarSign,
  Code2,
  Database,
  ExternalLink,
  KeyRound,
  LoaderCircle,
  Play,
  RefreshCcw,
  ShieldCheck,
  ShoppingBag,
  Sparkles,
  Terminal,
  Workflow,
  XCircle,
} from "lucide-react";

import { getCommerceManifest } from "@/lib/api/commerce";

import type { MerchantManifest } from "@/lib/types/commerce";

export default function AgentCommercePage() {
  const [manifest, setManifest] =
    useState<MerchantManifest | null>(null);

  const [loading, setLoading] = useState(true);

  const [error, setError] =
    useState<string | null>(null);

  const [developerOpen, setDeveloperOpen] =
    useState(false);

  async function loadManifest() {
    setLoading(true);

    try {
      const result =
        await getCommerceManifest();

      setManifest(result);
      setError(null);
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "Unable to connect to AI commerce."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadManifest();
  }, []);

  const moneyActions = useMemo(() => {
    return (
      manifest?.capabilities.filter(
        (item) => item.money_action
      ).length ?? 0
    );
  }, [manifest]);

  const protectedActions = useMemo(() => {
    return (
      manifest?.capabilities.filter(
        (item) =>
          item.requires_authorization
      ).length ?? 0
    );
  }, [manifest]);

  function openShoppingDemo() {
    window.location.href = "/";
  }

  function openAuditTrail() {
    window.location.href =
      "/merchant/audit";
  }

  return (
    <main className="ac-page">
      <div className="ac-container">
        {/* HERO */}

        <section className="ac-hero">
          <div className="ac-hero-copy">
            <span className="ac-eyebrow">
              <Sparkles size={13} />
              AI GROWTH & AGENTIC COMMERCE
            </span>

            <h1>
              Your store is ready
              <br />
              for AI buyers.
            </h1>

            <p>
              OccasionCart exposes a structured
              merchant catalog to AI buyers,
              supports bounded checkout actions,
              requires explicit authorization for
              money movement, and keeps every
              important commerce action auditable.
            </p>

            <div className="ac-hero-actions">
              <button
                type="button"
                className="primary-button"
                onClick={openShoppingDemo}
              >
                <Play size={15} />
                Open AI Shopping Demo
                <ExternalLink size={13} />
              </button>

              <button
                type="button"
                className="secondary-button"
                onClick={openAuditTrail}
              >
                <ShieldCheck size={15} />
                View Audit Trail
              </button>
            </div>

            <div className="hero-proof">
              <ProofPill
                icon={<ShoppingBag size={13} />}
                text="Agent-readable catalog"
              />

              <ProofPill
                icon={
                  <CircleDollarSign
                    size={13}
                  />
                }
                text="Bounded money actions"
              />

              <ProofPill
                icon={<KeyRound size={13} />}
                text="Explicit authorization"
              />
            </div>
          </div>

          <div className="ac-status-card">
            <div className="status-top">
              <div>
                <span>
                  COMMERCE STATUS
                </span>

                <h3>
                  {loading
                    ? "Connecting..."
                    : error
                      ? "Needs attention"
                      : "Ready for AI buyers"}
                </h3>
              </div>

              <div
                className={`status-icon ${
                  error ? "bad" : ""
                }`}
              >
                {loading ? (
                  <LoaderCircle
                    size={20}
                    className="spin"
                  />
                ) : error ? (
                  <XCircle size={20} />
                ) : (
                  <CheckCircle2
                    size={20}
                  />
                )}
              </div>
            </div>

            <div className="status-lines">
              <StatusLine
                label="Gateway"
                value={
                  error
                    ? "Offline"
                    : loading
                      ? "Checking"
                      : "Connected"
                }
                ok={!error && !loading}
              />

              <StatusLine
                label="Payment mode"
                value="Razorpay Test"
                ok
              />

              <StatusLine
                label="Currency"
                value={
                  manifest?.currency ??
                  "INR"
                }
                ok
              />

              <StatusLine
                label="Authorization"
                value="Explicit"
                ok
              />
            </div>

            {error && (
              <button
                className="retry-button"
                type="button"
                onClick={() => {
                  void loadManifest();
                }}
              >
                <RefreshCcw size={14} />
                Retry connection
              </button>
            )}
          </div>
        </section>

        {/* KPI */}

        <section className="ac-kpis">
          <MetricCard
            icon={<Bot size={17} />}
            label="AI Gateway"
            value={
              loading
                ? "Checking"
                : error
                  ? "Offline"
                  : "Live"
            }
            detail="Merchant gateway availability"
          />

          <MetricCard
            icon={
              <Workflow size={17} />
            }
            label="Capabilities"
            value={
              manifest
                ? String(
                    manifest.capabilities
                      .length
                  )
                : "—"
            }
            detail="Actions exposed to AI buyers"
          />

          <MetricCard
            icon={
              <CircleDollarSign
                size={17}
              />
            }
            label="Money actions"
            value={String(moneyActions)}
            detail="Capabilities that can spend"
          />

          <MetricCard
            icon={
              <KeyRound size={17} />
            }
            label="Protected"
            value={String(
              protectedActions
            )}
            detail="Actions requiring approval"
          />
        </section>

        {/* REQUIREMENT COVERAGE */}

        <section className="ac-section">
          <SectionTitle
            eyebrow="END-TO-END COMMERCE"
            title="From shopper intent to protected checkout"
            description="The shopper experience runs on the storefront while the merchant gateway keeps commerce actions structured, bounded and controlled."
          />

          <div className="flow-grid">
            <FlowStep
              number="01"
              icon={
                <Database size={18} />
              }
              title="Discover"
              text="AI reads active product and availability information from the merchant catalog."
            />

            <FlowArrow />

            <FlowStep
              number="02"
              icon={
                <ShoppingBag size={18} />
              }
              title="Build the look"
              text="The shopping agent matches products to the shopper's occasion, intent and budget."
            />

            <FlowArrow />

            <FlowStep
              number="03"
              icon={
                <CircleDollarSign
                  size={18}
                />
              }
              title="Bound the quote"
              text="The server calculates the amount and validates it against the delegated spending limit."
            />

            <FlowArrow />

            <FlowStep
              number="04"
              icon={
                <ShieldCheck
                  size={18}
                />
              }
              title="Authorize"
              text="A money action proceeds only after buyer approval and final server validation."
            />
          </div>
        </section>

        {/* DEMO */}

        <section className="demo-section">
          <div className="demo-copy">
            <span className="ac-eyebrow">
              <Play size={13} />
              LIVE DEMO
            </span>

            <h2>
              Experience the actual
              shopper flow
            </h2>

            <p>
              Run the complete experience from
              the OccasionCart storefront:
              describe a look, let AI assemble
              products, review the selection and
              continue through the protected
              Razorpay test-mode checkout.
            </p>

            <button
              type="button"
              className="primary-button"
              onClick={openShoppingDemo}
            >
              <Sparkles size={15} />
              Launch Shopper Demo
              <ArrowRight size={14} />
            </button>
          </div>

          <div className="demo-journey">
            <JourneyRow
              number="1"
              title="Shopper prompt"
              text="Describe an occasion, style or budget."
            />

            <JourneyRow
              number="2"
              title="AI builds a look"
              text="Products are selected from the merchant catalog."
            />

            <JourneyRow
              number="3"
              title="Review & authorize"
              text="The shopper sees the proposed purchase before payment."
            />

            <JourneyRow
              number="4"
              title="Razorpay Test checkout"
              text="The protected checkout flow completes in test mode."
            />
          </div>
        </section>

        {/* CAPABILITIES + SAFETY */}

        <section className="two-column-section">
          <article className="ac-panel">
            <div className="panel-heading">
              <div className="panel-icon">
                <Terminal size={17} />
              </div>

              <div>
                <span className="panel-eyebrow">
                  LIVE CAPABILITIES
                </span>

                <h2>
                  What AI buyers can do
                </h2>
              </div>
            </div>

            <p className="panel-description">
              These capabilities are loaded
              directly from the merchant commerce
              manifest.
            </p>

            {loading && (
              <div className="loading-box">
                <LoaderCircle
                  size={16}
                  className="spin"
                />
                Loading merchant
                capabilities...
              </div>
            )}

            {error && (
              <div className="error-box">
                <AlertTriangle
                  size={16}
                />
                <span>{error}</span>
              </div>
            )}

            {manifest && (
              <div className="capability-stack">
                {manifest.capabilities.map(
                  (
                    capability,
                    index
                  ) => (
                    <div
                      className="capability-row"
                      key={
                        capability.path
                      }
                    >
                      <div className="capability-index">
                        {String(
                          index + 1
                        ).padStart(
                          2,
                          "0"
                        )}
                      </div>

                      <div className="capability-main">
                        <strong>
                          {
                            capability.name
                          }
                        </strong>

                        <code>
                          {
                            capability.method
                          }{" "}
                          {
                            capability.path
                          }
                        </code>
                      </div>

                      <div className="capability-tags">
                        <span
                          className={
                            capability.money_action
                              ? "money-tag"
                              : "safe-tag"
                          }
                        >
                          {capability.money_action
                            ? "Money action"
                            : "No spend"}
                        </span>

                        {capability.requires_authorization && (
                          <span className="auth-tag">
                            Authorization
                          </span>
                        )}
                      </div>
                    </div>
                  )
                )}
              </div>
            )}
          </article>

          <article className="ac-panel safety-panel">
            <div className="panel-heading">
              <div className="panel-icon">
                <ShieldCheck
                  size={17}
                />
              </div>

              <div>
                <span className="panel-eyebrow">
                  SAFETY CONTROLS
                </span>

                <h2>
                  Every spend stays gated
                </h2>
              </div>
            </div>

            <p className="panel-description">
              AI may request commerce actions,
              but the merchant server remains the
              final authority.
            </p>

            <div className="safety-list">
              {manifest?.guardrails?.length ? (
                manifest.guardrails.map(
                  (guardrail) => (
                    <SafetyItem
                      key={guardrail}
                      text={guardrail}
                    />
                  )
                )
              ) : (
                <>
                  <SafetyItem text="Only valid merchant SKUs are accepted." />

                  <SafetyItem text="Requested quantity must be available." />

                  <SafetyItem text="The delegated spending limit cannot be exceeded." />

                  <SafetyItem text="Money actions require explicit buyer authorization." />

                  <SafetyItem text="Price and stock are validated again before execution." />
                </>
              )}
            </div>

            <div className="safety-callout">
              <KeyRound size={17} />

              <div>
                <strong>
                  Explicit approval required
                </strong>

                <span>
                  AI cannot silently complete
                  a protected money action.
                </span>
              </div>
            </div>
          </article>
        </section>

        {/* HACKATHON BAR */}

        <section className="bar-section">
          <div className="bar-heading">
            <div>
              <span className="panel-eyebrow">
                COMMERCE SAFETY BAR
              </span>

              <h2>
                Explainable. Bounded.
                Gated. Auditable.
              </h2>
            </div>

            <button
              type="button"
              className="secondary-button"
              onClick={openAuditTrail}
            >
              <ShieldCheck size={14} />
              Open Audit Trail
            </button>
          </div>

          <div className="bar-grid">
            <RequirementCard
              icon={
                <Sparkles size={17} />
              }
              title="Explainable"
              text="The shopper can see what the AI selected and the commerce action being proposed."
            />

            <RequirementCard
              icon={
                <CircleDollarSign
                  size={17}
                />
              }
              title="Bounded"
              text="Checkout requests remain constrained by a delegated maximum spend."
            />

            <RequirementCard
              icon={
                <KeyRound size={17} />
              }
              title="Gated"
              text="Protected money actions require explicit buyer authorization."
            />

            <RequirementCard
              icon={
                <ShieldCheck
                  size={17}
                />
              }
              title="Auditable"
              text="Commerce decisions and execution results can be inspected in the merchant audit trail."
            />
          </div>

          <div className="failure-card">
            <div className="failure-icon">
              <AlertTriangle
                size={18}
              />
            </div>

            <div className="failure-main">
              <span>
                FAILURE HANDLING
              </span>

              <strong>
                Changed or stale quote is
                rejected before spend
              </strong>

              <p>
                If price or availability changes
                after a quote is created, execution
                is stopped and the shopper must
                review an updated quote instead of
                silently spending against stale
                commerce data.
              </p>
            </div>

            <div className="failure-result">
              <strong>₹0</strong>
              <span>
                unintended spend
              </span>
            </div>
          </div>
        </section>

        {/* DEVELOPER DETAILS */}

        <section className="developer-section">
          <button
            type="button"
            className="developer-toggle"
            onClick={() =>
              setDeveloperOpen(
                !developerOpen
              )
            }
          >
            <div>
              <Code2 size={18} />

              <div>
                <strong>
                  Developer & protocol
                  details
                </strong>

                <span>
                  Manifest, commerce
                  endpoints and authorization
                  contract
                </span>
              </div>
            </div>

            <ChevronDown
              size={19}
              className={
                developerOpen
                  ? "rotate"
                  : ""
              }
            />
          </button>

          {developerOpen && (
            <div className="developer-content">
              <div className="manifest-summary">
                <div>
                  <span>
                    PROTOCOL VERSION
                  </span>

                  <strong>
                    {manifest?.protocol_version ??
                      "Unavailable"}
                  </strong>
                </div>

                <div>
                  <span>
                    CURRENCY
                  </span>

                  <strong>
                    {manifest?.currency ??
                      "INR"}
                  </strong>
                </div>

                <div>
                  <span>
                    PAYMENT MODE
                  </span>

                  <strong>
                    Razorpay Test
                  </strong>
                </div>

                <div>
                  <span>
                    AUTHORIZATION
                  </span>

                  <strong>
                    Explicit gate
                  </strong>
                </div>
              </div>

              <div className="code-columns">
                <CodeBlock
                  title="Create bounded quote"
                  code={`POST /api/v1/commerce/quote

{
  "items": [
    {
      "sku": "JEW-KUNDAN-001",
      "quantity": 1
    }
  ],
  "max_amount_paise": 600000
}`}
                />

                <CodeBlock
                  title="Authorized execute"
                  code={`POST /api/v1/commerce/execute

{
  "quote_id": "q_<server_quote>",
  "items": [...],
  "max_amount_paise": 600000,
  "buyer_authorized": true,
  "buyer_reference": "ai-buyer"
}`}
                />
              </div>
            </div>
          )}
        </section>
      </div>

      <style jsx global>{`
        .ac-page {
          --wine: #651329;
          --wine-dark: #4c0c1d;
          --wine-soft: #f7e9ed;
          --paper: #fffdfb;
          --cream: #fbf8f6;
          --border: #eadedb;
          --text: #561124;
          --body: #735e64;
          --muted: #9c878d;
          --green: #238653;
          --green-soft: #eaf7ef;
          --amber: #956300;
          --amber-soft: #fff4dc;
          --red: #a43d48;
          --red-soft: #fff0f0;

          min-height: 100vh;
          padding: 34px 34px 72px;
          background: var(--cream);
          color: var(--text);
        }

        .ac-container {
          width: 100%;
          max-width: 1180px;
          margin: 0 auto;
        }

        /* HERO */

        .ac-hero {
          display: grid;
          grid-template-columns:
            minmax(0, 1.35fr)
            minmax(280px, 0.65fr);
          gap: 28px;
          align-items: stretch;
        }

        .ac-hero-copy {
          padding: 8px 0;
        }

        .ac-eyebrow,
        .panel-eyebrow {
          display: inline-flex;
          align-items: center;
          gap: 6px;
          color: #8b747a;
          font-size: 10px;
          font-weight: 800;
          letter-spacing: 0.11em;
        }

        .ac-hero h1 {
          max-width: 650px;
          margin: 12px 0 13px;
          color: var(--wine);
          font-family:
            Georgia,
            "Times New Roman",
            serif;
          font-size: clamp(
            32px,
            4vw,
            44px
          );
          font-weight: 500;
          line-height: 1.08;
          letter-spacing: -0.035em;
        }

        .ac-hero-copy > p {
          max-width: 700px;
          margin: 0;
          color: var(--body);
          font-size: 13px;
          line-height: 1.7;
        }

        .ac-hero-actions {
          display: flex;
          flex-wrap: wrap;
          gap: 9px;
          margin-top: 20px;
        }

        .primary-button,
        .secondary-button,
        .retry-button {
          border: 0;
          cursor: pointer;
          font-family: inherit;
          transition:
            transform 0.15s ease,
            background 0.15s ease,
            border-color 0.15s ease;
        }

        .primary-button {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          gap: 7px;
          min-height: 39px;
          padding: 0 14px;
          border-radius: 9px;
          background: var(--wine);
          color: #fff;
          font-size: 11px;
          font-weight: 800;
        }

        .primary-button:hover {
          background: var(--wine-dark);
          transform: translateY(-1px);
        }

        .secondary-button {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          gap: 7px;
          min-height: 39px;
          padding: 0 14px;
          border: 1px solid var(--border);
          border-radius: 9px;
          background: #fff;
          color: var(--wine);
          font-size: 11px;
          font-weight: 800;
        }

        .secondary-button:hover {
          border-color: #cfaeb7;
          background: #fffafa;
        }

        .hero-proof {
          display: flex;
          flex-wrap: wrap;
          gap: 7px;
          margin-top: 17px;
        }

        .proof-pill {
          display: inline-flex;
          align-items: center;
          gap: 5px;
          padding: 6px 9px;
          border: 1px solid #eadbdd;
          border-radius: 999px;
          background: #fff;
          color: #76545d;
          font-size: 9px;
          font-weight: 700;
        }

        /* STATUS */

        .ac-status-card {
          padding: 20px;
          border: 1px solid var(--border);
          border-radius: 15px;
          background: var(--paper);
          box-shadow:
            0 12px 28px
            rgba(76, 20, 37, 0.04);
        }

        .status-top {
          display: flex;
          justify-content: space-between;
          align-items: flex-start;
          gap: 14px;
          padding-bottom: 16px;
          border-bottom: 1px solid #eee5e3;
        }

        .status-top span {
          display: block;
          margin-bottom: 5px;
          color: var(--muted);
          font-size: 9px;
          font-weight: 800;
          letter-spacing: 0.1em;
        }

        .status-top h3 {
          margin: 0;
          color: var(--wine);
          font-size: 15px;
          line-height: 1.35;
        }

        .status-icon {
          width: 38px;
          height: 38px;
          display: grid;
          flex-shrink: 0;
          place-items: center;
          border-radius: 50%;
          background: var(--green-soft);
          color: var(--green);
        }

        .status-icon.bad {
          background: var(--red-soft);
          color: var(--red);
        }

        .status-lines {
          display: grid;
          gap: 10px;
          padding-top: 16px;
        }

        .status-line {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
        }

        .status-line > span {
          color: var(--body);
          font-size: 10px;
        }

        .status-value {
          display: flex;
          align-items: center;
          gap: 6px;
          color: var(--text);
          font-size: 9px;
          font-weight: 800;
        }

        .status-dot {
          width: 6px;
          height: 6px;
          border-radius: 50%;
          background: #aaa;
        }

        .status-dot.ok {
          background: #31a268;
        }

        .retry-button {
          width: 100%;
          display: flex;
          justify-content: center;
          align-items: center;
          gap: 6px;
          margin-top: 15px;
          padding: 9px;
          border-radius: 8px;
          background: var(--red-soft);
          color: var(--red);
          font-size: 10px;
          font-weight: 800;
        }

        /* KPI */

        .ac-kpis {
          display: grid;
          grid-template-columns:
            repeat(4, 1fr);
          gap: 11px;
          margin: 19px 0;
        }

        .metric-card {
          padding: 16px;
          border: 1px solid var(--border);
          border-radius: 13px;
          background: var(--paper);
        }

        .metric-icon {
          width: 31px;
          height: 31px;
          display: grid;
          place-items: center;
          border-radius: 8px;
          background: var(--wine-soft);
          color: var(--wine);
        }

        .metric-card > strong {
          display: block;
          margin-top: 12px;
          color: var(--wine);
          font-size: 20px;
          font-weight: 700;
        }

        .metric-card > span {
          display: block;
          margin-top: 3px;
          color: var(--text);
          font-size: 10px;
          font-weight: 800;
        }

        .metric-card > p {
          margin: 4px 0 0;
          color: var(--muted);
          font-size: 8px;
          line-height: 1.45;
        }

        /* GENERAL SECTIONS */

        .ac-section,
        .demo-section,
        .bar-section {
          margin-top: 17px;
          padding: 24px;
          border: 1px solid var(--border);
          border-radius: 15px;
          background: var(--paper);
        }

        .section-title {
          max-width: 720px;
          margin-bottom: 20px;
        }

        .section-title > span {
          color: var(--muted);
          font-size: 9px;
          font-weight: 800;
          letter-spacing: 0.1em;
        }

        .section-title h2,
        .ac-panel h2,
        .demo-copy h2,
        .bar-heading h2 {
          margin: 6px 0 7px;
          color: var(--wine);
          font-family:
            Georgia,
            "Times New Roman",
            serif;
          font-size: 21px;
          font-weight: 500;
          line-height: 1.25;
          letter-spacing: -0.02em;
        }

        .section-title p,
        .panel-description,
        .demo-copy > p {
          margin: 0;
          color: var(--body);
          font-size: 11px;
          line-height: 1.65;
        }

        /* FLOW */

        .flow-grid {
          display: grid;
          grid-template-columns:
            1fr auto
            1fr auto
            1fr auto
            1fr;
          gap: 8px;
          align-items: stretch;
        }

        .flow-step {
          min-height: 142px;
          padding: 15px;
          border: 1px solid #eee1df;
          border-radius: 11px;
          background: #fff;
        }

        .flow-number {
          display: flex;
          align-items: center;
          justify-content: space-between;
          color: #b09ca1;
          font-size: 8px;
          font-weight: 800;
        }

        .flow-number div {
          width: 31px;
          height: 31px;
          display: grid;
          place-items: center;
          border-radius: 8px;
          background: var(--wine-soft);
          color: var(--wine);
        }

        .flow-step strong {
          display: block;
          margin-top: 17px;
          color: var(--wine);
          font-size: 11px;
        }

        .flow-step p {
          margin: 6px 0 0;
          color: var(--body);
          font-size: 9px;
          line-height: 1.55;
        }

        .flow-arrow {
          display: grid;
          place-items: center;
          color: #c5b2b6;
        }

        /* DEMO */

        .demo-section {
          display: grid;
          grid-template-columns:
            minmax(0, 0.9fr)
            minmax(360px, 1.1fr);
          gap: 30px;
          background:
            linear-gradient(
              135deg,
              #fffdfb,
              #fcf5f5
            );
        }

        .demo-copy {
          align-self: center;
        }

        .demo-copy .primary-button {
          margin-top: 17px;
        }

        .demo-journey {
          display: grid;
          gap: 8px;
        }

        .journey-row {
          display: grid;
          grid-template-columns:
            29px 1fr;
          gap: 10px;
          padding: 11px;
          border: 1px solid #eadfdd;
          border-radius: 10px;
          background: #fff;
        }

        .journey-number {
          width: 28px;
          height: 28px;
          display: grid;
          place-items: center;
          border-radius: 7px;
          background: var(--wine-soft);
          color: var(--wine);
          font-size: 9px;
          font-weight: 900;
        }

        .journey-row strong {
          display: block;
          color: var(--text);
          font-size: 10px;
        }

        .journey-row span {
          display: block;
          margin-top: 3px;
          color: var(--muted);
          font-size: 8px;
          line-height: 1.45;
        }

        /* CAPABILITIES */

        .two-column-section {
          display: grid;
          grid-template-columns:
            1.15fr 0.85fr;
          gap: 17px;
          margin-top: 17px;
        }

        .ac-panel {
          padding: 22px;
          border: 1px solid var(--border);
          border-radius: 15px;
          background: var(--paper);
        }

        .panel-heading {
          display: flex;
          align-items: center;
          gap: 11px;
          margin-bottom: 7px;
        }

        .panel-heading h2 {
          margin-bottom: 0;
        }

        .panel-icon {
          width: 35px;
          height: 35px;
          display: grid;
          flex-shrink: 0;
          place-items: center;
          border-radius: 9px;
          background: var(--wine-soft);
          color: var(--wine);
        }

        .capability-stack {
          display: grid;
          gap: 7px;
          margin-top: 17px;
        }

        .capability-row {
          display: grid;
          grid-template-columns:
            30px 1fr auto;
          gap: 10px;
          align-items: center;
          padding: 11px;
          border: 1px solid #eee2df;
          border-radius: 9px;
          background: #fff;
        }

        .capability-index {
          color: #b09aa0;
          font-size: 8px;
          font-weight: 900;
        }

        .capability-main strong,
        .capability-main code {
          display: block;
        }

        .capability-main strong {
          color: var(--wine);
          font-size: 10px;
        }

        .capability-main code {
          margin-top: 3px;
          color: #857177;
          font-size: 8px;
        }

        .capability-tags {
          display: flex;
          flex-wrap: wrap;
          justify-content: flex-end;
          gap: 4px;
        }

        .capability-tags span {
          padding: 4px 6px;
          border-radius: 999px;
          font-size: 7px;
          font-weight: 900;
          text-transform: uppercase;
        }

        .safe-tag {
          background: var(--green-soft);
          color: var(--green);
        }

        .money-tag {
          background: var(--amber-soft);
          color: var(--amber);
        }

        .auth-tag {
          background: var(--wine-soft);
          color: var(--wine);
        }

        .loading-box,
        .error-box {
          display: flex;
          align-items: center;
          gap: 7px;
          margin-top: 17px;
          padding: 12px;
          border-radius: 9px;
          font-size: 9px;
        }

        .loading-box {
          background: #f8f4f3;
          color: var(--body);
        }

        .error-box {
          background: var(--red-soft);
          color: var(--red);
        }

        /* SAFETY */

        .safety-panel {
          background:
            linear-gradient(
              145deg,
              #fffdfb,
              #fff9f7
            );
        }

        .safety-list {
          display: grid;
          gap: 9px;
          margin-top: 17px;
        }

        .safety-item {
          display: flex;
          gap: 8px;
          align-items: flex-start;
          color: #6b575d;
          font-size: 9px;
          line-height: 1.5;
        }

        .safety-check {
          width: 19px;
          height: 19px;
          display: grid;
          flex-shrink: 0;
          place-items: center;
          border-radius: 50%;
          background: var(--green-soft);
          color: var(--green);
        }

        .safety-callout {
          display: flex;
          align-items: center;
          gap: 9px;
          margin-top: 18px;
          padding: 11px;
          border: 1px solid #ead9dc;
          border-radius: 9px;
          background: var(--wine-soft);
          color: var(--wine);
        }

        .safety-callout strong,
        .safety-callout span {
          display: block;
        }

        .safety-callout strong {
          font-size: 9px;
        }

        .safety-callout span {
          margin-top: 2px;
          color: #805a64;
          font-size: 8px;
        }

        /* BAR */

        .bar-heading {
          display: flex;
          justify-content: space-between;
          align-items: center;
          gap: 20px;
        }

        .bar-grid {
          display: grid;
          grid-template-columns:
            repeat(4, 1fr);
          gap: 9px;
          margin-top: 17px;
        }

        .requirement-card {
          padding: 14px;
          border: 1px solid #eee2df;
          border-radius: 10px;
          background: #fff;
        }

        .requirement-icon {
          width: 31px;
          height: 31px;
          display: grid;
          place-items: center;
          border-radius: 8px;
          background: var(--wine-soft);
          color: var(--wine);
        }

        .requirement-card strong {
          display: block;
          margin-top: 11px;
          color: var(--wine);
          font-size: 10px;
        }

        .requirement-card p {
          margin: 5px 0 0;
          color: var(--body);
          font-size: 8px;
          line-height: 1.55;
        }

        .failure-card {
          display: grid;
          grid-template-columns:
            auto 1fr auto;
          gap: 12px;
          align-items: center;
          margin-top: 12px;
          padding: 14px;
          border: 1px solid #f0d9d9;
          border-radius: 11px;
          background: #fff9f8;
        }

        .failure-icon {
          width: 36px;
          height: 36px;
          display: grid;
          place-items: center;
          border-radius: 9px;
          background: var(--red-soft);
          color: var(--red);
        }

        .failure-main > span {
          color: #a77b82;
          font-size: 7px;
          font-weight: 900;
          letter-spacing: 0.1em;
        }

        .failure-main > strong {
          display: block;
          margin-top: 3px;
          color: var(--wine);
          font-size: 10px;
        }

        .failure-main > p {
          max-width: 700px;
          margin: 4px 0 0;
          color: var(--body);
          font-size: 8px;
          line-height: 1.5;
        }

        .failure-result {
          min-width: 95px;
          text-align: right;
        }

        .failure-result strong {
          display: block;
          color: var(--green);
          font-size: 17px;
        }

        .failure-result span {
          color: var(--muted);
          font-size: 7px;
        }

        /* DEVELOPER */

        .developer-section {
          margin-top: 17px;
          overflow: hidden;
          border: 1px solid var(--border);
          border-radius: 14px;
          background: var(--paper);
        }

        .developer-toggle {
          width: 100%;
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: 16px 19px;
          border: 0;
          background: transparent;
          cursor: pointer;
          color: var(--wine);
        }

        .developer-toggle > div {
          display: flex;
          align-items: center;
          gap: 10px;
          text-align: left;
        }

        .developer-toggle strong,
        .developer-toggle span {
          display: block;
        }

        .developer-toggle strong {
          font-size: 10px;
        }

        .developer-toggle span {
          margin-top: 2px;
          color: var(--muted);
          font-size: 8px;
        }

        .developer-toggle svg {
          transition:
            transform 0.2s ease;
        }

        .developer-toggle svg.rotate {
          transform: rotate(180deg);
        }

        .developer-content {
          padding: 0 19px 19px;
          border-top: 1px solid #eee5e3;
        }

        .manifest-summary {
          display: grid;
          grid-template-columns:
            repeat(4, 1fr);
          gap: 8px;
          padding: 16px 0;
        }

        .manifest-summary > div {
          padding: 10px;
          border-radius: 8px;
          background: #faf5f4;
        }

        .manifest-summary span,
        .manifest-summary strong {
          display: block;
        }

        .manifest-summary span {
          color: var(--muted);
          font-size: 7px;
          font-weight: 900;
          letter-spacing: 0.07em;
        }

        .manifest-summary strong {
          margin-top: 4px;
          color: var(--wine);
          font-size: 9px;
        }

        .code-columns {
          display: grid;
          grid-template-columns:
            1fr 1fr;
          gap: 10px;
        }

        .code-title {
          margin-bottom: 6px;
          color: #755b62;
          font-size: 8px;
          font-weight: 900;
        }

        .code-block {
          min-width: 0;
        }

        .code-block pre {
          min-height: 190px;
          overflow: auto;
          box-sizing: border-box;
          margin: 0;
          padding: 14px;
          border-radius: 9px;
          background: #281b20;
          color: #f8edf0;
          font-size: 8px;
          line-height: 1.65;
        }

        .spin {
          animation:
            ac-spin
            0.8s linear infinite;
        }

        @keyframes ac-spin {
          to {
            transform: rotate(360deg);
          }
        }

        @media (
          max-width: 1080px
        ) {
          .ac-kpis,
          .bar-grid {
            grid-template-columns:
              repeat(2, 1fr);
          }

          .flow-grid {
            grid-template-columns:
              repeat(2, 1fr);
          }

          .flow-arrow {
            display: none;
          }

          .manifest-summary {
            grid-template-columns:
              repeat(2, 1fr);
          }
        }

        @media (
          max-width: 900px
        ) {
          .ac-hero,
          .demo-section,
          .two-column-section {
            grid-template-columns: 1fr;
          }
        }

        @media (
          max-width: 680px
        ) {
          .ac-page {
            padding:
              24px
              14px
              60px;
          }

          .ac-hero h1 {
            font-size: 31px;
          }

          .ac-kpis,
          .flow-grid,
          .bar-grid,
          .manifest-summary,
          .code-columns {
            grid-template-columns: 1fr;
          }

          .ac-section,
          .demo-section,
          .bar-section,
          .ac-panel {
            padding: 18px;
          }

          .bar-heading {
            align-items: flex-start;
            flex-direction: column;
          }

          .capability-row {
            grid-template-columns:
              25px 1fr;
          }

          .capability-tags {
            grid-column: 2;
            justify-content:
              flex-start;
          }

          .failure-card {
            grid-template-columns:
              auto 1fr;
          }

          .failure-result {
            grid-column: 2;
            text-align: left;
          }
        }
      `}</style>
    </main>
  );
}

/* COMPONENTS */

function StatusLine({
  label,
  value,
  ok,
}: {
  label: string;
  value: string;
  ok?: boolean;
}) {
  return (
    <div className="status-line">
      <span>{label}</span>

      <div className="status-value">
        <i
          className={`status-dot ${
            ok ? "ok" : ""
          }`}
        />

        {value}
      </div>
    </div>
  );
}

function MetricCard({
  icon,
  label,
  value,
  detail,
}: {
  icon: ReactNode;
  label: string;
  value: string;
  detail: string;
}) {
  return (
    <article className="metric-card">
      <div className="metric-icon">
        {icon}
      </div>

      <strong>{value}</strong>
      <span>{label}</span>
      <p>{detail}</p>
    </article>
  );
}

function ProofPill({
  icon,
  text,
}: {
  icon: ReactNode;
  text: string;
}) {
  return (
    <span className="proof-pill">
      {icon}
      {text}
    </span>
  );
}

function SectionTitle({
  eyebrow,
  title,
  description,
}: {
  eyebrow: string;
  title: string;
  description: string;
}) {
  return (
    <div className="section-title">
      <span>{eyebrow}</span>
      <h2>{title}</h2>
      <p>{description}</p>
    </div>
  );
}

function FlowStep({
  number,
  icon,
  title,
  text,
}: {
  number: string;
  icon: ReactNode;
  title: string;
  text: string;
}) {
  return (
    <article className="flow-step">
      <div className="flow-number">
        <span>{number}</span>
        <div>{icon}</div>
      </div>

      <strong>{title}</strong>
      <p>{text}</p>
    </article>
  );
}

function FlowArrow() {
  return (
    <div className="flow-arrow">
      <ArrowRight size={15} />
    </div>
  );
}

function JourneyRow({
  number,
  title,
  text,
}: {
  number: string;
  title: string;
  text: string;
}) {
  return (
    <div className="journey-row">
      <div className="journey-number">
        {number}
      </div>

      <div>
        <strong>{title}</strong>
        <span>{text}</span>
      </div>
    </div>
  );
}

function SafetyItem({
  text,
}: {
  text: string;
}) {
  return (
    <div className="safety-item">
      <div className="safety-check">
        <Check size={12} />
      </div>

      <span>{text}</span>
    </div>
  );
}

function RequirementCard({
  icon,
  title,
  text,
}: {
  icon: ReactNode;
  title: string;
  text: string;
}) {
  return (
    <article className="requirement-card">
      <div className="requirement-icon">
        {icon}
      </div>

      <strong>{title}</strong>
      <p>{text}</p>
    </article>
  );
}

function CodeBlock({
  title,
  code,
}: {
  title: string;
  code: string;
}) {
  return (
    <div className="code-block">
      <div className="code-title">
        {title}
      </div>

      <pre>{code}</pre>
    </div>
  );
}