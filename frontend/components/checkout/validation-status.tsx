import {
  CheckCircle2,
  LoaderCircle,
  ShieldCheck,
  TriangleAlert,
} from "lucide-react";


type ValidationState =
  | "loading"
  | "valid"
  | "invalid";


export function ValidationStatus({
  state,
}: {
  state: ValidationState;
}) {
  const content =
    state === "loading"
      ? {
          icon: (
            <LoaderCircle
              size={19}
              className="validation-spinner"
            />
          ),
          eyebrow:
            "CHECKING",
          title:
            "Validating your cart",
          description:
            "Checking stock, prices, cart version and approval status before payment.",
        }
      : state === "valid"
        ? {
            icon: (
              <CheckCircle2
                size={19}
              />
            ),
            eyebrow:
              "VALIDATED",
            title:
              "Ready for payment",
            description:
              "Your approved cart passed the latest backend checks and can proceed securely.",
          }
        : {
            icon: (
              <TriangleAlert
                size={19}
              />
            ),
            eyebrow:
              "ACTION REQUIRED",
            title:
              "Checkout paused",
            description:
              "Something changed after approval. Review the recovery details before continuing.",
          };


  return (
    <div
      className={`
        validation-status
        validation-${state}
      `}
    >
      <div className="validation-icon">
        {content.icon}
      </div>

      <div className="validation-content">
        <div className="validation-heading">
          <div>
            <span className="validation-eyebrow">
              {content.eyebrow}
            </span>

            <h3>
              {content.title}
            </h3>
          </div>

          <ValidationBadge
            state={state}
          />
        </div>

        <p>
          {content.description}
        </p>

        {state === "loading" && (
          <div className="validation-progress">
            <div />
          </div>
        )}

        {state === "valid" && (
          <div className="validation-note">
            <ShieldCheck
              size={12}
            />

            Backend validation passed
          </div>
        )}

        {state === "invalid" && (
          <div className="validation-note">
            <TriangleAlert
              size={12}
            />

            Payment remains disabled
          </div>
        )}
      </div>


      <style jsx>{`
        .validation-status {
          width: 100%;

          display: flex;
          align-items: flex-start;

          gap: 12px;

          padding: 15px;

          border:
            1px solid
            transparent;

          border-radius: 13px;

          transition:
            border-color 180ms ease,
            background 180ms ease;
        }


        .validation-loading {
          border-color:
            #e5d8d5;

          background:
            linear-gradient(
              135deg,
              #fffdfb,
              #faf5f2
            );

          color:
            var(--brand);
        }


        .validation-valid {
          border-color:
            #cfe4d5;

          background:
            linear-gradient(
              135deg,
              #f5fbf6,
              #edf7ef
            );

          color:
            var(--success);
        }


        .validation-invalid {
          border-color:
            #efd1ce;

          background:
            linear-gradient(
              135deg,
              #fff7f5,
              #fcedea
            );

          color:
            #a43e35;
        }


        .validation-icon {
          width: 38px;
          height: 38px;

          flex-shrink: 0;

          display: grid;
          place-items: center;

          border-radius: 11px;

          background:
            rgba(
              255,
              255,
              255,
              0.78
            );

          border:
            1px solid
            rgba(
              255,
              255,
              255,
              0.9
            );

          box-shadow:
            0 5px 16px
            rgba(
              60,
              30,
              37,
              0.05
            );
        }


        .validation-content {
          min-width: 0;
          flex: 1;
        }


        .validation-heading {
          display: flex;

          align-items:
            flex-start;

          justify-content:
            space-between;

          gap: 12px;
        }


        .validation-eyebrow {
          display: block;

          margin-bottom: 3px;

          font-size: 7px;
          font-weight: 850;

          letter-spacing:
            0.11em;

          opacity: 0.72;
        }


        .validation-content h3 {
          margin: 0;

          font-family:
            Georgia,
            "Times New Roman",
            serif;

          color:
            #43111f;

          font-size: 17px;

          font-weight: 500;
        }


        .validation-content p {
          max-width: 520px;

          margin:
            5px 0 0;

          color:
            var(--muted);

          font-size: 9px;

          line-height: 1.55;
        }


        .validation-note {
          width: fit-content;

          display: flex;

          align-items: center;

          gap: 5px;

          margin-top: 9px;

          font-size: 8px;

          font-weight: 700;
        }


        .validation-progress {
          width: 100%;
          height: 3px;

          margin-top: 11px;

          overflow: hidden;

          border-radius: 999px;

          background:
            #eadfda;
        }


        .validation-progress
          div {
          width: 42%;
          height: 100%;

          border-radius: inherit;

          background:
            var(--brand);

          animation:
            validation-progress
            1.3s ease-in-out
            infinite;
        }


        :global(
          .validation-spinner
        ) {
          animation:
            validation-spin
            0.85s linear
            infinite;
        }


        @keyframes validation-spin {
          to {
            transform:
              rotate(360deg);
          }
        }


        @keyframes validation-progress {
          0% {
            transform:
              translateX(-110%);
          }

          50% {
            transform:
              translateX(80%);
          }

          100% {
            transform:
              translateX(250%);
          }
        }


        @media (
          max-width: 520px
        ) {
          .validation-status {
            padding: 13px;

            gap: 10px;
          }


          .validation-icon {
            width: 34px;
            height: 34px;
          }


          .validation-heading {
            gap: 8px;
          }


          .validation-content h3 {
            font-size: 16px;
          }
        }
      `}</style>
    </div>
  );
}


function ValidationBadge({
  state,
}: {
  state: ValidationState;
}) {
  const label =
    state === "loading"
      ? "Checking"
      : state === "valid"
        ? "Passed"
        : "Paused";

  return (
    <>
      <span
        className={`
          validation-badge
          validation-badge-${state}
        `}
      >
        <span />

        {label}
      </span>

      <style jsx>{`
        .validation-badge {
          flex-shrink: 0;

          display: inline-flex;

          align-items: center;

          gap: 5px;

          padding:
            5px 8px;

          border-radius:
            999px;

          font-size: 7px;

          font-weight: 800;

          letter-spacing:
            0.04em;
        }


        .validation-badge
          > span {
          width: 5px;
          height: 5px;

          border-radius:
            50%;

          background:
            currentColor;
        }


        .validation-badge-loading {
          background:
            #f3e8eb;

          color:
            var(--brand);
        }


        .validation-badge-valid {
          background:
            #dcefe1;

          color:
            var(--success);
        }


        .validation-badge-invalid {
          background:
            #f6dfdc;

          color:
            #a43e35;
        }
      `}</style>
    </>
  );
}