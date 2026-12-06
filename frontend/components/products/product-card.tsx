"use client";

import Image from "next/image";
import {
  Check,
  Loader2,
  Plus,
  Sparkles,
} from "lucide-react";

import type { PlannedProduct } from "@/lib/types/agent";

interface ProductCardProps {
  product: PlannedProduct;

  selected?: boolean;
  busy?: boolean;

  actionLabel?: string;
  pairingNote?: string | null;

  onSelect?: (
    product: PlannedProduct,
  ) => void | Promise<void>;
}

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
  ).format(paise / 100);
}

function formatCategory(
  value: string,
) {
  return value
    .replaceAll("_", " ")
    .toLowerCase()
    .replace(/\b\w/g, (letter) =>
      letter.toUpperCase(),
    );
}

export default function ProductCard({
  product,
  selected = false,
  busy = false,
  actionLabel = "Add to Look",
  pairingNote,
  onSelect,
}: ProductCardProps) {
  const handleSelect = async () => {
    if (
      busy ||
      selected ||
      !onSelect
    ) {
      return;
    }

    await onSelect(product);
  };

  return (
    <article
      className={`product-card ${
        selected ? "selected" : ""
      }`}
    >
      <div className="image-wrap">
        {product.image_url ? (
          <Image
            src={product.image_url}
            alt={product.name}
            fill
            sizes="(max-width: 700px) 80vw, (max-width: 1200px) 36vw, 260px"
            className="product-image"
          />
        ) : (
          <div className="image-placeholder">
            <Sparkles size={25} />
            <span>
              OccasionCart
            </span>
          </div>
        )}

        <div className="category-pill">
          {formatCategory(
            String(product.category),
          )}
        </div>

        {selected && (
          <div className="selected-pill">
            <Check size={13} />
            Selected
          </div>
        )}
      </div>

      <div className="content">
        <div className="top-row">
          <div>
            <p className="sku">
              {product.sku}
            </p>

            <h3>
              {product.name}
            </h3>
          </div>

          <strong className="price">
            {formatMoney(
              product.price_paise,
            )}
          </strong>
        </div>

        {product.primary_color && (
          <div className="color-row">
            <span
              className="color-dot"
              aria-hidden="true"
            />

            <span>
              {product.primary_color}
            </span>
          </div>
        )}

        {pairingNote && (
          <div className="pairing-note">
            <Sparkles size={14} />

            <span>
              {pairingNote}
            </span>
          </div>
        )}

        <div className="reason">
          <span className="reason-label">
            Why this works
          </span>

          <p>
            {product.reason ||
              "Fits the requested look and available budget using a real catalog product."}
          </p>
        </div>

        <button
          type="button"
          className="select-button"
          disabled={
            busy ||
            selected ||
            !onSelect
          }
          onClick={handleSelect}
        >
          {busy ? (
            <>
              <Loader2
                size={16}
                className="spinner"
              />
              Updating...
            </>
          ) : selected ? (
            <>
              <Check size={16} />
              Selected
            </>
          ) : (
            <>
              <Plus size={16} />
              {actionLabel}
            </>
          )}
        </button>
      </div>

      <style jsx>{`
        .product-card {
          min-width: 0;
          overflow: hidden;

          border: 1px solid
            var(--border);
          border-radius: 18px;

          background:
            var(--surface-strong);

          box-shadow:
            0 8px 26px
            rgba(77, 35, 44, 0.05);

          transition:
            transform 180ms ease,
            box-shadow 180ms ease,
            border-color 180ms ease;
        }

        .product-card:hover {
          transform:
            translateY(-2px);

          border-color:
            rgba(
              91,
              15,
              34,
              0.22
            );

          box-shadow:
            0 14px 34px
            rgba(77, 35, 44, 0.09);
        }

        .product-card.selected {
          border-color:
            rgba(
              91,
              15,
              34,
              0.5
            );

          box-shadow:
            0 0 0 2px
              rgba(
                91,
                15,
                34,
                0.07
              ),
            0 14px 34px
              rgba(
                77,
                35,
                44,
                0.09
              );
        }

        .image-wrap {
          position: relative;

          width: 100%;
          aspect-ratio: 4 / 5;

          overflow: hidden;

          background:
            #f1e8e4;
        }

        .image-wrap :global(
            .product-image
          ) {
          object-fit: cover;

          transition:
            transform 300ms ease;
        }

        .product-card:hover
          .image-wrap
          :global(
            .product-image
          ) {
          transform: scale(1.025);
        }

        .image-placeholder {
          position: absolute;
          inset: 0;

          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;

          gap: 8px;

          color: var(--muted);

          background:
            linear-gradient(
              145deg,
              #f7eeea,
              #efe1dd
            );
        }

        .image-placeholder span {
          font-size: 12px;
          letter-spacing: 0.08em;
          text-transform: uppercase;
        }

        .category-pill,
        .selected-pill {
          position: absolute;
          top: 12px;

          display: inline-flex;
          align-items: center;
          gap: 5px;

          padding: 7px 10px;

          border-radius: 999px;

          font-size: 10px;
          font-weight: 700;
          letter-spacing: 0.07em;
          text-transform: uppercase;

          backdrop-filter:
            blur(8px);
        }

        .category-pill {
          left: 12px;

          color:
            var(--brand);

          background:
            rgba(
              255,
              250,
              247,
              0.92
            );

          border:
            1px solid
            rgba(
              91,
              15,
              34,
              0.12
            );
        }

        .selected-pill {
          right: 12px;

          color: white;

          background:
            rgba(
              91,
              15,
              34,
              0.94
            );
        }

        .content {
          padding: 16px;
        }

        .top-row {
          display: flex;
          justify-content:
            space-between;
          align-items:
            flex-start;

          gap: 12px;
        }

        .sku {
          margin: 0 0 5px;

          color: var(--muted);

          font-size: 10px;
          font-weight: 700;
          letter-spacing: 0.08em;
          text-transform: uppercase;
        }

        h3 {
          margin: 0;

          color:
            var(--foreground);

          font-family:
            Georgia,
            "Times New Roman",
            serif;

          font-size: 18px;
          line-height: 1.18;
          font-weight: 600;
        }

        .price {
          flex-shrink: 0;

          color: var(--brand);

          font-size: 15px;
          line-height: 1.2;
        }

        .color-row {
          display: flex;
          align-items: center;

          gap: 7px;

          margin-top: 11px;

          color: var(--muted);

          font-size: 12px;
          text-transform:
            capitalize;
        }

        .color-dot {
          width: 8px;
          height: 8px;

          border-radius: 50%;

          background:
            var(--brand-soft);

          border:
            1px solid
            rgba(
              91,
              15,
              34,
              0.24
            );
        }

        .pairing-note {
          display: flex;
          align-items: center;

          gap: 7px;

          margin-top: 12px;
          padding: 9px 10px;

          border:
            1px solid
            #eadbd0;

          border-radius: 10px;

          color:
            #74552c;

          background:
            #fbf5eb;

          font-size: 11px;
          font-weight: 650;
        }

        .reason {
          margin-top: 14px;
          padding-top: 13px;

          border-top:
            1px solid
            var(--border);
        }

        .reason-label {
          display: block;

          margin-bottom: 6px;

          color:
            var(--brand);

          font-size: 9px;
          font-weight: 800;
          letter-spacing: 0.11em;
          text-transform: uppercase;
        }

        .reason p {
          margin: 0;

          color: var(--muted);

          font-size: 12px;
          line-height: 1.55;
        }

        .select-button {
          width: 100%;

          display: flex;
          align-items: center;
          justify-content: center;

          gap: 7px;

          margin-top: 15px;
          padding: 11px 14px;

          border: 1px solid
            var(--brand);
          border-radius: 11px;

          color: white;
          background:
            var(--brand);

          font-size: 12px;
          font-weight: 750;

          cursor: pointer;

          transition:
            background 150ms ease,
            transform 150ms ease,
            opacity 150ms ease;
        }

        .select-button:hover:not(
            :disabled
          ) {
          background:
            var(--brand-hover);

          transform:
            translateY(-1px);
        }

        .select-button:disabled {
          cursor: default;
        }

        .product-card.selected
          .select-button {
          color:
            var(--brand);

          background:
            var(--brand-soft);

          border-color:
            rgba(
              91,
              15,
              34,
              0.18
            );
        }

        .select-button:disabled:not(
            .product-card.selected
              .select-button
          ) {
          opacity: 0.7;
        }

        .spinner {
          animation:
            spin 0.8s linear
            infinite;
        }

        @keyframes spin {
          to {
            transform:
              rotate(360deg);
          }
        }

        @media (
          max-width: 640px
        ) {
          .content {
            padding: 14px;
          }

          h3 {
            font-size: 17px;
          }
        }
      `}</style>
    </article>
  );
}