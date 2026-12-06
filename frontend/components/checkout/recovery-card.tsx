import {
  AlertCircle,
  ShieldAlert,
  TriangleAlert,
} from "lucide-react";


export function RecoveryCard({
  title,
  message,
}: {
  title: string;
  message: string;
}) {
  return (
    <div className="recovery-card">
      <div className="recovery-icon">
        <TriangleAlert
          size={19}
        />
      </div>

      <div className="recovery-content">
        <div className="recovery-heading">
          <div>
            <span className="recovery-eyebrow">
              CHECKOUT ATTENTION
            </span>

            <h3>
              {title}
            </h3>
          </div>

          <span className="recovery-badge">
            <span />
            Action needed
          </span>
        </div>

        <p>
          {message}
        </p>

        <div className="recovery-footer">
          <ShieldAlert
            size={13}
          />

          <span>
            Payment remains protected
            until this issue is resolved.
          </span>
        </div>
      </div>

      <style jsx>{`
        .recovery-card {
          width: 100%;

          display: flex;
          align-items: flex-start;

          gap: 13px;

          padding: 17px;

          border:
            1px solid
            #edcbc5;

          border-radius: 14px;

          background:
            linear-gradient(
              135deg,
              #fff9f7 0%,
              #fdf0ed 100%
            );

          box-shadow:
            0 10px 28px
            rgba(
              124,
              51,
              43,
              0.05
            );
        }

        .recovery-icon {
          width: 39px;
          height: 39px;

          flex-shrink: 0;

          display: grid;
          place-items: center;

          border:
            1px solid
            #efd4cf;

          border-radius: 11px;

          background:
            rgba(
              255,
              255,
              255,
              0.8
            );

          color:
            #a6453c;
        }

        .recovery-content {
          min-width: 0;
          flex: 1;
        }

        .recovery-heading {
          display: flex;

          align-items:
            flex-start;

          justify-content:
            space-between;

          gap: 14px;
        }

        .recovery-eyebrow {
          display: block;

          margin-bottom: 3px;

          color:
            #a6453c;

          font-size: 7px;
          font-weight: 850;

          letter-spacing:
            0.11em;
        }

        .recovery-heading h3 {
          margin: 0;

          font-family:
            Georgia,
            "Times New Roman",
            serif;

          color:
            #5b2025;

          font-size: 17px;
          font-weight: 500;

          line-height: 1.25;
        }

        .recovery-content > p {
          max-width: 590px;

          margin:
            6px 0 0;

          color:
            #79676a;

          font-size: 10px;

          line-height: 1.6;
        }

        .recovery-badge {
          flex-shrink: 0;

          display: inline-flex;
          align-items: center;

          gap: 5px;

          padding:
            5px 8px;

          border-radius:
            999px;

          background:
            #f5deda;

          color:
            #9b3f37;

          font-size: 7px;
          font-weight: 800;
        }

        .recovery-badge
          > span {
          width: 5px;
          height: 5px;

          border-radius: 50%;

          background:
            currentColor;
        }

        .recovery-footer {
          width: fit-content;

          display: flex;
          align-items: center;

          gap: 5px;

          margin-top: 10px;

          padding:
            6px 8px;

          border-radius: 7px;

          background:
            rgba(
              255,
              255,
              255,
              0.62
            );

          color:
            #92514a;

          font-size: 8px;
          font-weight: 650;
        }

        .recovery-footer svg {
          flex-shrink: 0;
        }

        @media (
          max-width: 520px
        ) {
          .recovery-card {
            gap: 10px;

            padding: 14px;
          }

          .recovery-icon {
            width: 35px;
            height: 35px;
          }

          .recovery-heading {
            flex-direction:
              column;

            gap: 7px;
          }

          .recovery-heading h3 {
            font-size: 16px;
          }

          .recovery-footer {
            align-items:
              flex-start;
          }
        }
      `}</style>
    </div>
  );
}