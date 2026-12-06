"use client";

import {
  ArrowRight,
  LockKeyhole,
  ShieldCheck,
} from "lucide-react";


export function ApprovalBanner({
  onApprove,
}: {
  onApprove: () => void;
}) {
  return (
    <div className="approval-banner">
      <div className="approval-banner-icon">
        <ShieldCheck size={20} />
      </div>

      <span className="approval-banner-label">
        HUMAN APPROVAL
      </span>

      <h3>
        Ready when you are.
      </h3>

      <p>
        AI has finished curating
        this cart. Only you can
        approve the final version
        before checkout.
      </p>

      <div className="approval-banner-security">
        <LockKeyhole
          size={13}
        />

        No payment can start
        without your approval.
      </div>

      <button
        onClick={
          onApprove
        }
      >
        Review & Approve

        <ArrowRight
          size={16}
        />
      </button>

      <style jsx>{`
        .approval-banner {
          padding: 21px;

          border:
            1px solid
            #dec7cd;

          border-radius:
            17px;

          background:
            linear-gradient(
              145deg,
              #fff8f9,
              #f8eaed
            );

          box-shadow:
            0 13px 34px
            rgba(
              75,
              31,
              44,
              0.05
            );
        }

        .approval-banner-icon {
          width: 38px;
          height: 38px;

          margin-bottom: 14px;

          display: grid;
          place-items:
            center;

          border-radius:
            11px;

          background:
            #6f263c;

          color: white;
        }

        .approval-banner-label {
          display: block;

          color:
            var(--brand);

          font-size: 8px;
          font-weight: 800;

          letter-spacing:
            0.11em;
        }

        .approval-banner h3 {
          margin:
            5px 0 7px;

          font-family:
            Georgia,
            "Times New Roman",
            serif;

          font-size: 23px;
          font-weight: 500;

          color:
            #43111f;
        }

        .approval-banner > p {
          margin: 0;

          color:
            var(--muted);

          font-size: 10px;

          line-height: 1.6;
        }

        .approval-banner-security {
          display: flex;

          align-items:
            center;

          gap: 6px;

          margin-top: 13px;

          padding:
            9px 10px;

          border:
            1px solid
            #ead8dc;

          border-radius:
            9px;

          background:
            rgba(
              255,
              255,
              255,
              0.62
            );

          color:
            #76545d;

          font-size: 8px;
        }

        .approval-banner button {
          width: 100%;

          min-height: 47px;

          margin-top: 15px;

          padding:
            0 15px;

          border: 0;

          border-radius:
            10px;

          display: flex;

          align-items:
            center;

          justify-content:
            center;

          gap: 7px;

          background:
            linear-gradient(
              135deg,
              #701e38,
              #521326
            );

          color: white;

          cursor: pointer;

          font-size: 11px;
          font-weight: 750;

          box-shadow:
            0 10px 23px
            rgba(
              91,
              20,
              42,
              0.16
            );

          transition:
            transform
              150ms ease,
            box-shadow
              150ms ease;
        }

        .approval-banner
          button:hover {
          transform:
            translateY(-1px);

          box-shadow:
            0 13px 28px
            rgba(
              91,
              20,
              42,
              0.21
            );
        }
      `}</style>
    </div>
  );
}