"use client";

import {
  useState,
} from "react";

import {
  AlertTriangle,
  LoaderCircle,
  Search,
  ScrollText,
} from "lucide-react";

import {
  getSessionAudit,
} from "@/lib/api/audit";

import {
  AuditTimeline,
} from "@/components/merchant/audit-timeline";

import type {
  AuditTrail,
} from "@/lib/types/audit";

export default function AuditPage() {
  const [
    sessionId,
    setSessionId,
  ] = useState("");

  const [
    audit,
    setAudit,
  ] = useState<AuditTrail | null>(
    null
  );

  const [
    loading,
    setLoading,
  ] = useState(false);

  const [
    error,
    setError,
  ] = useState<string | null>(
    null
  );

  async function loadAudit() {
    const id = sessionId.trim();

    if (!id) {
      setError(
        "Please enter a session ID."
      );

      return;
    }

    setLoading(true);
    setError(null);

    try {
      const result =
        await getSessionAudit(id);

      setAudit(result);
    } catch (requestError) {
      setAudit(null);

      setError(
        requestError instanceof Error
          ? requestError.message
          : "Unable to load audit trail."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="audit-page">
      <div className="audit-container">
        <header className="audit-header">
          <div>
            <span className="audit-eyebrow">
              AUDIT TRAIL
            </span>

            <h1>
              Session Audit
            </h1>

            <p>
              Inspect recorded agent,
              checkout and payment events
              for a shopping session.
            </p>
          </div>
        </header>

        <section className="audit-search-card">
          <div className="audit-search-heading">
            <div className="audit-search-icon">
              <Search size={18} />
            </div>

            <div>
              <strong>
                Find session
              </strong>

              <p>
                Enter a shopping session ID
                to inspect its complete audit
                trail.
              </p>
            </div>
          </div>

          <div className="audit-search-row">
            <input
              type="text"
              value={sessionId}
              placeholder="Enter session ID"
              onChange={(event) => {
                setSessionId(
                  event.target.value
                );
              }}
              onKeyDown={(event) => {
                if (
                  event.key === "Enter"
                ) {
                  void loadAudit();
                }
              }}
            />

            <button
              type="button"
              disabled={loading}
              onClick={() => {
                void loadAudit();
              }}
            >
              {loading ? (
                <>
                  <LoaderCircle
                    size={16}
                    className="audit-spin"
                  />
                  Loading
                </>
              ) : (
                <>
                  <Search size={16} />
                  View Audit
                </>
              )}
            </button>
          </div>

          {error && (
            <div className="audit-error">
              <AlertTriangle
                size={16}
              />

              {error}
            </div>
          )}
        </section>

        {!audit &&
          !loading &&
          !error && (
            <section className="audit-empty">
              <div className="audit-empty-icon">
                <ScrollText
                  size={25}
                />
              </div>

              <strong>
                No session selected
              </strong>

              <p>
                Search for a session above
                to view its recorded events.
              </p>
            </section>
          )}

        {audit && (
          <>
            <section className="audit-summary">
              <div>
                <span>
                  SESSION ID
                </span>

                <strong>
                  {audit.session_id}
                </strong>
              </div>

              <div>
                <span>
                  TOTAL EVENTS
                </span>

                <strong>
                  {audit.total}
                </strong>
              </div>
            </section>

            <section className="audit-events">
              <div className="audit-events-heading">
                <div>
                  <span>
                    EVENT HISTORY
                  </span>

                  <h2>
                    Recorded Events
                  </h2>
                </div>

                <small>
                  {audit.total}{" "}
                  {audit.total === 1
                    ? "event"
                    : "events"}
                </small>
              </div>

              {audit.events.length >
              0 ? (
                <AuditTimeline
                  events={
                    audit.events
                  }
                />
              ) : (
                <div className="audit-no-events">
                  No audit events were
                  recorded for this
                  session.
                </div>
              )}
            </section>
          </>
        )}
      </div>

      <AuditPageStyles />
    </main>
  );
}

function AuditPageStyles() {
  return (
    <style jsx global>{`
      .audit-page {
        min-height: 100vh;
        padding: 42px 38px 90px;
        background: #fbf8f6;
      }

      .audit-container {
        width: 100%;
        max-width: 1180px;
      }

      .audit-header {
        margin-bottom: 28px;
      }

      .audit-eyebrow,
      .audit-events-heading span,
      .audit-summary span {
        display: block;
        margin-bottom: 7px;
        color: var(--muted);
        font-size: 10px;
        font-weight: 800;
        letter-spacing: 0.13em;
      }

      .audit-header h1 {
        margin: 0;
        color: #541023;
        font-size: clamp(
          34px,
          4vw,
          45px
        );
        letter-spacing: -0.035em;
      }

      .audit-header p {
        max-width: 580px;
        margin: 10px 0 0;
        color: var(--muted);
        font-size: 13px;
        line-height: 1.65;
      }

      .audit-search-card,
      .audit-events,
      .audit-empty {
        border: 1px solid
          var(--border);
        border-radius: 14px;
        background: #fffdfb;
      }

      .audit-search-card {
        padding: 22px;
      }

      .audit-search-heading {
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 18px;
      }

      .audit-search-icon {
        width: 39px;
        height: 39px;
        display: grid;
        place-items: center;
        flex-shrink: 0;
        border-radius: 10px;
        background:
          var(--brand-soft);
        color: var(--brand);
      }

      .audit-search-heading strong {
        color: #541023;
        font-size: 14px;
      }

      .audit-search-heading p {
        margin: 4px 0 0;
        color: var(--muted);
        font-size: 10px;
      }

      .audit-search-row {
        display: grid;
        grid-template-columns:
          minmax(0, 1fr) auto;
        gap: 10px;
      }

      .audit-search-row input {
        min-height: 44px;
        padding: 0 13px;
        border: 1px solid
          var(--border);
        border-radius: 9px;
        outline: none;
        background: white;
        color: #541023;
        font-size: 12px;
      }

      .audit-search-row input:focus {
        border-color:
          var(--brand);
      }

      .audit-search-row button {
        min-height: 44px;
        padding: 0 17px;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 7px;
        border: none;
        border-radius: 9px;
        background: var(--brand);
        color: white;
        cursor: pointer;
        font-weight: 700;
      }

      .audit-search-row button:disabled {
        opacity: 0.65;
        cursor: not-allowed;
      }

      .audit-error {
        margin-top: 14px;
        padding: 11px 13px;
        display: flex;
        align-items: center;
        gap: 8px;
        border-radius: 8px;
        background: #fff1ed;
        color: #9d283f;
        font-size: 11px;
      }

      .audit-empty {
        min-height: 260px;
        margin-top: 18px;
        display: grid;
        place-items: center;
        align-content: center;
        text-align: center;
      }

      .audit-empty-icon {
        width: 52px;
        height: 52px;
        display: grid;
        place-items: center;
        margin-bottom: 12px;
        border-radius: 50%;
        background:
          var(--brand-soft);
        color: var(--brand);
      }

      .audit-empty strong {
        color: #541023;
      }

      .audit-empty p {
        margin: 6px 0 0;
        color: var(--muted);
        font-size: 11px;
      }

      .audit-summary {
        display: grid;
        grid-template-columns:
          minmax(0, 2fr)
          minmax(160px, 0.5fr);
        gap: 14px;
        margin-top: 18px;
      }

      .audit-summary > div {
        padding: 18px;
        border: 1px solid
          var(--border);
        border-radius: 12px;
        background: #fffdfb;
      }

      .audit-summary strong {
        display: block;
        overflow-wrap: anywhere;
        color: #541023;
        font-size: 16px;
      }

      .audit-events {
        margin-top: 18px;
        padding: 22px;
      }

      .audit-events-heading {
        display: flex;
        justify-content:
          space-between;
        align-items: flex-start;
        gap: 15px;
        margin-bottom: 18px;
      }

      .audit-events-heading h2 {
        margin: 0;
        color: #541023;
        font-size: 21px;
      }

      .audit-events-heading small {
        color: var(--muted);
        font-size: 10px;
      }

      .audit-no-events {
        padding: 35px 10px;
        text-align: center;
        color: var(--muted);
        font-size: 12px;
      }

      .audit-spin {
        animation:
          audit-spin
          0.9s linear infinite;
      }

      @keyframes audit-spin {
        to {
          transform:
            rotate(360deg);
        }
      }

      @media (
        max-width: 650px
      ) {
        .audit-page {
          padding:
            28px 16px 70px;
        }

        .audit-search-row,
        .audit-summary {
          grid-template-columns:
            1fr;
        }

        .audit-search-row button {
          width: 100%;
        }
      }
    `}</style>
  );
}