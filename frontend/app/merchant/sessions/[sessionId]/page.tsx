"use client";

import {
  useParams,
  useRouter,
} from "next/navigation";

import {
  useCallback,
  useEffect,
  useState,
} from "react";

import {
  ArrowLeft,
  LoaderCircle,
  Sparkles,
} from "lucide-react";

import {
  getSessionAudit,
} from "@/lib/api/audit";

import type {
  AuditTrail,
} from "@/lib/types/audit";

import {
  AuditTimelinePremium,
} from "@/components/merchant/audit-timeline-premium";

import {
  DemoCommerceControls,
} from "@/components/merchant/demo-commerce-controls";


export default function SessionAuditPage() {
  const router =
    useRouter();

  const params =
    useParams<{
      sessionId: string;
    }>();

  const sessionId =
    params.sessionId;


  const [
    data,
    setData,
  ] =
    useState<AuditTrail | null>(
      null
    );

  const [
    loading,
    setLoading,
  ] =
    useState(true);

  const [
    error,
    setError,
  ] =
    useState<string | null>(
      null
    );


  const loadAudit =
    useCallback(
      async () => {
        setLoading(true);

        try {
          const result =
            await getSessionAudit(
              sessionId
            );

          setData(result);
          setError(null);
        } catch (
          requestError
        ) {
          setError(
            requestError instanceof
              Error
              ? requestError.message
              : "Unable to load audit trail."
          );
        } finally {
          setLoading(false);
        }
      },
      [sessionId]
    );


  useEffect(() => {
    void loadAudit();
  }, [loadAudit]);


  return (
    <main className="audit-page">

      <div className="oc-container audit-container">

        <button
          className="audit-back"
          onClick={() =>
            router.push(
              "/merchant"
            )
          }
        >
          <ArrowLeft
            size={16}
          />

          Back to dashboard
        </button>


        <div className="audit-heading">

          <div className="oc-chip">
            <Sparkles
              size={14}
              color="var(--brand)"
            />

            Explainable commerce
          </div>


          <h1>
            Agent Commerce
            Audit Trail
          </h1>


          <p>
            Every meaningful agent
            action, cart mutation,
            approval and payment event
            for this shopping session,
            in chronological order.
          </p>

        </div>


        <div className="oc-card audit-session-id">

          <span>
            SESSION ID
          </span>

          <code>
            {sessionId}
          </code>

        </div>


        {/* STEP 6 DEMO CONTROLS */}

        <DemoCommerceControls
          sessionId={
            sessionId
          }
          onChanged={
            loadAudit
          }
        />


        {loading && (
          <div className="audit-loading">

            <LoaderCircle
              className="audit-spin"
              size={24}
            />

            <p>
              Loading audit trail...
            </p>

          </div>
        )}


        {error && (
          <div className="audit-error">

            <p>
              {error}
            </p>

          </div>
        )}


        {data &&
          !loading && (
            <>
              <div className="audit-count">
                {data.total}{" "}
                recorded event
                {data.total !== 1
                  ? "s"
                  : ""}
              </div>


              <div className="audit-timeline-wrapper">

                <AuditTimelinePremium
                  events={
                    data.events
                  }
                />

              </div>
            </>
          )}

      </div>


      <AuditStyles />
    </main>
  );
}


function AuditStyles() {
  return (
    <style jsx global>{`
      .audit-page {
        min-height: 760px;
        padding:
          38px 0 100px;
      }

      .audit-container {
        max-width: 1000px;
      }

      .audit-back {
        border: 0;
        background:
          transparent;
        padding: 0;
        color:
          var(--muted);
        cursor: pointer;
        display:
          inline-flex;
        gap: 7px;
        align-items:
          center;
        font-size: 14px;
        font-weight: 500;
        transition:
          color 0.2s;
      }

      .audit-back:hover {
        color:
          var(--foreground);
      }

      .audit-heading {
        margin-top: 28px;
        max-width: 700px;
      }

      .audit-heading h1 {
        font-size:
          clamp(
            36px,
            5vw,
            52px
          );
        letter-spacing:
          -0.035em;
        margin:
          14px 0 10px;
        font-weight: 400;
        line-height: 1.1;
      }

      .audit-heading p {
        color:
          var(--muted);
        line-height: 1.7;
        font-size: 14px;
        max-width: 600px;
      }

      .audit-session-id {
        margin-top: 25px;
        padding:
          16px 20px;
        display: flex;
        justify-content:
          space-between;
        gap: 18px;
        align-items:
          center;
      }

      .audit-session-id span {
        color:
          var(--muted);
        font-size: 10px;
        font-weight: 800;
        letter-spacing:
          0.1em;
      }

      .audit-session-id code {
        overflow: hidden;
        text-overflow:
          ellipsis;
        font-size: 12px;
        font-family:
          "Courier New",
          monospace;
      }

      .audit-count {
        margin:
          28px 0 24px;
        color:
          var(--muted);
        font-size: 13px;
        font-weight: 500;
      }

      .audit-timeline-wrapper {
        display: grid;
        gap: 0;
      }

      .audit-loading,
      .audit-error {
        padding:
          40px 20px;
        margin-top: 25px;
        text-align: center;
      }

      .audit-loading {
        display: flex;
        flex-direction:
          column;
        align-items:
          center;
        gap: 16px;
        color:
          var(--muted);
      }

      .audit-error {
        background:
          rgba(
            154,
            38,
            60,
            0.05
          );
        border:
          1px solid
          rgba(
            154,
            38,
            60,
            0.15
          );
        border-radius:
          var(--radius-md);
        color:
          var(--danger);
      }

      .audit-error p {
        margin: 0;
      }

      .audit-spin {
        animation:
          audit-spin
          0.9s linear
          infinite;
      }

      @keyframes audit-spin {
        to {
          transform:
            rotate(360deg);
        }
      }

      @media (
        max-width: 600px
      ) {
        .audit-heading h1 {
          font-size: 32px;
        }

        .audit-session-id {
          align-items:
            flex-start;
          flex-direction:
            column;
        }

        .audit-count {
          margin-top: 20px;
        }
      }
    `}</style>
  );
}