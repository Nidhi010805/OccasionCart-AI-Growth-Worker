"use client";

import {
  Sparkles,
  WandSparkles,
} from "lucide-react";

type Props = {
  value: string;
  loading?: boolean;
  onChange: (
    value: string
  ) => void;
  onSubmit: () => void;
};

const suggestions = [
  "Jewellery aur premium karo",
  "Clutch cheaper kar do",
  "Footwear hata do",
];

export function RefinementChat({
  value,
  loading = false,
  onChange,
  onSubmit,
}: Props) {
  return (
    <div className="refinement-chat">
      <div className="refinement-chat-input-wrap">
        <div className="refinement-chat-input-head">
          <div>
            <WandSparkles
              size={14}
            />

            Tell AI what to change
          </div>

          <span>
            {value.length}/1500
          </span>
        </div>

        <textarea
          value={value}
          maxLength={1500}
          onChange={(event) =>
            onChange(
              event.target.value
            )
          }
          rows={4}
          placeholder="Example: Jewellery aur premium karo..."
        />
      </div>

      <div className="refinement-chat-suggestions">
        <span>
          Quick suggestions
        </span>

        <div>
          {suggestions.map(
            (suggestion) => (
              <button
                key={
                  suggestion
                }
                type="button"
                onClick={() =>
                  onChange(
                    suggestion
                  )
                }
              >
                <Sparkles
                  size={11}
                />

                {suggestion}
              </button>
            )
          )}
        </div>
      </div>

      <button
        type="button"
        className="refinement-chat-submit"
        disabled={
          loading ||
          !value.trim()
        }
        onClick={
          onSubmit
        }
      >
        {loading ? (
          <>
            <span className="refinement-loader" />
            Updating your look...
          </>
        ) : (
          <>
            <WandSparkles
              size={15}
            />
            Update My Look
          </>
        )}
      </button>

      <p className="refinement-chat-note">
        Your cart changes only after
        the backend validates the new
        catalog selection.
      </p>

      <style jsx>{`
        .refinement-chat {
          padding:
            12px 23px 22px;

          display: grid;
          gap: 14px;
        }

        .refinement-chat-input-wrap {
          display: grid;
          gap: 8px;
        }

        .refinement-chat-input-head {
          display: flex;

          justify-content:
            space-between;

          align-items:
            center;

          gap: 12px;
        }

        .refinement-chat-input-head
          > div {
          display:
            inline-flex;

          align-items:
            center;

          gap: 6px;

          color:
            var(--brand);

          font-size: 9px;
          font-weight: 800;

          letter-spacing:
            0.08em;

          text-transform:
            uppercase;
        }

        .refinement-chat-input-head
          > span {
          color:
            var(--muted);

          font-size: 8px;
        }

        .refinement-chat textarea {
          width: 100%;

          min-height: 112px;

          resize:
            vertical;

          padding: 14px;

          border:
            1px solid
            #e7d8d5;

          border-radius:
            12px;

          outline: none;

          background:
            #fffdfb;

          color:
            var(--foreground);

          font-family:
            inherit;

          font-size: 13px;
          line-height: 1.6;

          transition:
            border-color
              150ms ease,
            box-shadow
              150ms ease;
        }

        .refinement-chat textarea::placeholder {
          color:
            #ad9ca0;
        }

        .refinement-chat textarea:focus {
          border-color:
            #c99da8;

          box-shadow:
            0 0 0 4px
            rgba(
              112,
              38,
              58,
              0.055
            );
        }

        .refinement-chat-suggestions {
          display: grid;

          gap: 7px;
        }

        .refinement-chat-suggestions
          > span {
          color:
            var(--muted);

          font-size: 8px;

          font-weight: 700;

          letter-spacing:
            0.06em;

          text-transform:
            uppercase;
        }

        .refinement-chat-suggestions
          > div {
          display: flex;

          flex-wrap: wrap;

          gap: 7px;
        }

        .refinement-chat-suggestions
          button {
          display:
            inline-flex;

          align-items:
            center;

          gap: 5px;

          padding:
            7px 9px;

          border:
            1px solid
            #eadbd8;

          border-radius:
            999px;

          background:
            #fffdfb;

          color:
            #74535b;

          cursor: pointer;

          font-size: 9px;

          transition:
            transform
              140ms ease,
            background
              140ms ease,
            border-color
              140ms ease;
        }

        .refinement-chat-suggestions
          button:hover {
          transform:
            translateY(-1px);

          border-color:
            #d7b8bf;

          background:
            #faeff1;
        }

        .refinement-chat-submit {
          width: 100%;

          min-height: 46px;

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
            0 10px 22px
            rgba(
              91,
              20,
              42,
              0.15
            );

          transition:
            transform
              150ms ease,
            box-shadow
              150ms ease,
            opacity
              150ms ease;
        }

        .refinement-chat-submit:hover:not(
            :disabled
          ) {
          transform:
            translateY(-1px);

          box-shadow:
            0 13px 28px
            rgba(
              91,
              20,
              42,
              0.2
            );
        }

        .refinement-chat-submit:disabled {
          cursor:
            not-allowed;

          opacity: 0.56;
        }

        .refinement-loader {
          width: 13px;
          height: 13px;

          border:
            2px solid
            rgba(
              255,
              255,
              255,
              0.34
            );

          border-top-color:
            white;

          border-radius:
            999px;

          animation:
            refinement-spin
            0.8s linear
            infinite;
        }

        .refinement-chat-note {
          margin: -4px 0 0;

          text-align:
            center;

          color:
            var(--muted);

          font-size: 8px;
          line-height: 1.45;
        }

        @keyframes refinement-spin {
          to {
            transform:
              rotate(360deg);
          }
        }

        @media (
          max-width: 520px
        ) {
          .refinement-chat {
            padding:
              10px 18px
              18px;
          }

          .refinement-chat textarea {
            min-height:
              100px;
          }
        }
      `}</style>
    </div>
  );
}