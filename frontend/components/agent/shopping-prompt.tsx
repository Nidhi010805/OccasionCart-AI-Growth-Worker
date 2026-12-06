"use client";

import type {
  FormEvent,
} from "react";

import {
  ArrowRight,
  Sparkles,
} from "lucide-react";

type Props = {
  value: string;
  loading?: boolean;
  onChange: (
    value: string
  ) => void;
  onSubmit: () => void;
};

export function ShoppingPrompt({
  value,
  loading = false,
  onChange,
  onSubmit,
}: Props) {
  function handleSubmit(
    event: FormEvent
  ) {
    event.preventDefault();
    onSubmit();
  }

  const characterCount =
    value.length;

  return (
    <form
      onSubmit={
        handleSubmit
      }
      className="shopping-prompt"
    >
      <div className="shopping-prompt-label">
        <div>
          <Sparkles
            size={13}
          />

          Describe your occasion
        </div>

        <span>
          {characterCount}
          /3000
        </span>
      </div>

      <div className="shopping-prompt-input-wrap">
        <textarea
          id="shopping-prompt"
          value={value}
          onChange={(event) =>
            onChange(
              event.target.value
            )
          }
          maxLength={3000}
          rows={7}
          placeholder="Example: Bhai ki shaadi hai, lavender lehenga already hai. Budget 10k hai. Jewellery premium chahiye..."
        />

        <div className="shopping-prompt-hint">
          <span>
            Occasion
          </span>

          <span>
            Budget
          </span>

          <span>
            Outfit
          </span>

          <span>
            Style
          </span>
        </div>
      </div>

      <button
        type="submit"
        disabled={
          loading ||
          !value.trim()
        }
        className="shopping-prompt-submit"
      >
        <span>
          {loading
            ? "Curating your look..."
            : "Build My Look"}
        </span>

        {loading ? (
          <span className="shopping-prompt-loader" />
        ) : (
          <ArrowRight
            size={17}
          />
        )}
      </button>

      <p className="shopping-prompt-disclaimer">
        AI only recommends products
        available in the merchant
        catalog. You approve the cart
        before payment.
      </p>

      <ShoppingPromptStyles />
    </form>
  );
}

function ShoppingPromptStyles() {
  return (
    <style jsx global>{`
      .shopping-prompt {
        padding:
          14px 27px 8px;

        display: grid;
        gap: 13px;
      }

      .shopping-prompt-label {
        display: flex;
        align-items: center;
        justify-content:
          space-between;

        gap: 16px;
      }

      .shopping-prompt-label
        > div {
        display: flex;
        align-items: center;
        gap: 6px;

        color:
          var(--brand);

        font-size: 10px;
        font-weight: 800;

        letter-spacing:
          0.08em;
        text-transform:
          uppercase;
      }

      .shopping-prompt-label
        > span {
        color:
          var(--muted);

        font-size: 9px;
      }

      .shopping-prompt-input-wrap {
        position: relative;
      }

      .shopping-prompt textarea {
        width: 100%;
        min-height: 180px;

        resize: vertical;

        padding:
          18px 18px 48px;

        border:
          1px solid
          #e7d8d5;

        border-radius:
          14px;

        outline: 0;

        background:
          #fffdfb;

        color:
          var(--foreground);

        font-family:
          inherit;

        font-size: 15px;
        line-height: 1.7;

        transition:
          border-color
            160ms ease,
          box-shadow
            160ms ease;
      }

      .shopping-prompt textarea::placeholder {
        color:
          #ad9ca0;
      }

      .shopping-prompt textarea:focus {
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

      .shopping-prompt-hint {
        position: absolute;

        left: 14px;
        right: 14px;
        bottom: 12px;

        display: flex;
        flex-wrap: wrap;
        gap: 6px;

        pointer-events: none;
      }

      .shopping-prompt-hint
        span {
        padding:
          4px 7px;

        border:
          1px solid
          #eadbd8;

        border-radius:
          999px;

        background:
          #faf5f2;

        color:
          #8b7277;

        font-size: 8px;
        font-weight: 700;
      }

      .shopping-prompt-submit {
        width: 100%;
        min-height: 50px;

        padding:
          0 18px;

        border: 0;
        border-radius:
          12px;

        display: flex;
        align-items: center;
        justify-content:
          center;

        gap: 8px;

        background:
          linear-gradient(
            135deg,
            #711f38,
            #561326
          );

        color: white;

        cursor: pointer;

        font-size: 13px;
        font-weight: 750;

        box-shadow:
          0 10px 24px
          rgba(
            92,
            20,
            43,
            0.17
          );

        transition:
          transform
            150ms ease,
          box-shadow
            150ms ease,
          opacity
            150ms ease;
      }

      .shopping-prompt-submit:hover:not(
          :disabled
        ) {
        transform:
          translateY(-1px);

        box-shadow:
          0 14px 30px
          rgba(
            92,
            20,
            43,
            0.22
          );
      }

      .shopping-prompt-submit:disabled {
        cursor:
          not-allowed;

        opacity: 0.62;
      }

      .shopping-prompt-loader {
        width: 15px;
        height: 15px;

        border:
          2px solid
          rgba(
            255,
            255,
            255,
            0.35
          );

        border-top-color:
          white;

        border-radius:
          999px;

        animation:
          shopping-prompt-spin
          0.8s linear infinite;
      }

      .shopping-prompt-disclaimer {
        margin:
          0 0 4px;

        text-align: center;

        color:
          var(--muted);

        font-size: 9px;
        line-height: 1.5;
      }

      @keyframes shopping-prompt-spin {
        to {
          transform:
            rotate(360deg);
        }
      }

      @media (
        max-width: 480px
      ) {
        .shopping-prompt {
          padding:
            12px 18px 5px;
        }

        .shopping-prompt textarea {
          min-height:
            165px;

          padding:
            15px 15px 48px;

          font-size:
            14px;
        }

        .shopping-prompt-submit {
          min-height:
            48px;
        }
      }
    `}</style>
  );
}