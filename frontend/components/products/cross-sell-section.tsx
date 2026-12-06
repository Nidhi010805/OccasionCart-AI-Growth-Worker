"use client";

import { useState } from "react";

import {
  CheckCircle2,
  Plus,
  Sparkles,
} from "lucide-react";

import {
  ProductImage,
} from "@/components/products/product-image";

import {
  addProductToCart,
} from "@/lib/api/cart";

import {
  formatINR,
} from "@/lib/utils/currency";

import type {
  AgentCart,
} from "@/lib/types/agent";

import type {
  Product,
} from "@/lib/types/product";

export function CrossSellSection({
  suggestions,
  cart,
  onCartUpdated,
}: {
  suggestions: Product[];
  cart: AgentCart;
  onCartUpdated: (cart: AgentCart) => void;
}) {
  const [pendingId, setPendingId] = useState<string | null>(null);
  const [addedName, setAddedName] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const cartProductIds = new Set(
    cart.items.map((item) => item.product_id),
  );
  const availableSuggestions = suggestions.filter(
    (product) =>
      !cartProductIds.has(product.product_id) &&
      product.price_paise <= cart.remaining_paise,
  );

  async function handleAdd(product: Product) {
    setPendingId(product.product_id);
    setError(null);

    try {
      const updatedCart = await addProductToCart(
        cart.cart_id,
        product.product_id,
      );

      onCartUpdated(updatedCart);
      setAddedName(product.name);
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "Unable to add this item to your look.",
      );
    } finally {
      setPendingId(null);
    }
  }

  if (!availableSuggestions.length && !addedName) {
    return null;
  }

  return (
    <section className="cross-sell-section">
      <div className="cross-sell-heading">
        <div>
          <span>OPTIONAL ADDITIONS</span>
          <h2>Complete the Look</h2>
          <p>
            Optional additions selected to complement your look and fit your
            remaining budget.
          </p>
        </div>
        <div className="cross-sell-budget">
          <span>REMAINING BUDGET</span>
          <strong>{formatINR(cart.remaining_paise)}</strong>
        </div>
      </div>

      {addedName && (
        <div className="cross-sell-success">
          <CheckCircle2 size={15} />
          Added {addedName} to your look.
        </div>
      )}

      {error && (
        <div className="cross-sell-error">{error}</div>
      )}

      <div className="cross-sell-grid">
        {availableSuggestions.map((product) => (
          <article className="cross-sell-card" key={product.product_id}>
            <ProductImage
              imageUrl={product.image_url}
              name={product.name}
              category={product.category}
              size="lg"
            />

            <div className="cross-sell-card-body">
              <span className="cross-sell-optional">OPTIONAL</span>
              <span className="cross-sell-category">{product.category}</span>
              <h3>{product.name}</h3>
              <strong className="cross-sell-price">
                {formatINR(product.price_paise)}
              </strong>

              {product.reason && (
                <div className="cross-sell-reason">
                  <div>
                    <Sparkles size={11} />
                    Why it complements your look
                  </div>
                  <p>{product.reason}</p>
                </div>
              )}

              <button
                className="cross-sell-button"
                disabled={pendingId !== null}
                onClick={() => void handleAdd(product)}
              >
                <Plus size={15} />
                {pendingId === product.product_id
                  ? "Adding..."
                  : "Add to Look"}
              </button>
            </div>
          </article>
        ))}
      </div>

      <style jsx>{`
        .cross-sell-section {
          display: grid;
          gap: 18px;
          padding: 28px 0 34px;
          border-top: 1px solid var(--border);
          border-bottom: 1px solid var(--border);
        }

        .cross-sell-heading {
          display: flex;
          align-items: flex-end;
          justify-content: space-between;
          gap: 20px;
        }

        .cross-sell-heading span,
        .cross-sell-optional,
        .cross-sell-category,
        .cross-sell-budget span {
          color: var(--brand);
          font-size: 10px;
          font-weight: 800;
          letter-spacing: 0.1em;
          text-transform: uppercase;
        }

        .cross-sell-heading h2 {
          margin: 5px 0 5px;
          font-size: 28px;
        }

        .cross-sell-heading p {
          max-width: 540px;
          margin: 0;
          color: var(--muted);
          font-size: 13px;
          line-height: 1.6;
        }

        .cross-sell-budget {
          flex: 0 0 auto;
          display: grid;
          gap: 5px;
          text-align: right;
        }

        .cross-sell-budget strong {
          color: var(--foreground);
          font-size: 18px;
        }

        .cross-sell-grid {
          display: grid;
          grid-template-columns: repeat(3, minmax(0, 1fr));
          gap: 12px;
        }

        .cross-sell-card {
          min-width: 0;
          display: grid;
          gap: 12px;
          padding: 13px;
          border: 1px solid var(--border);
          border-radius: 13px;
          background: rgba(255, 253, 251, 0.82);
        }

        .cross-sell-card :global(.product-image) {
          width: 100% !important;
          height: 150px !important;
        }

        .cross-sell-card-body {
          min-width: 0;
          display: grid;
          align-content: start;
          gap: 5px;
        }

        .cross-sell-optional {
          color: var(--gold);
          font-size: 9px;
        }

        .cross-sell-category {
          color: var(--muted);
          font-size: 9px;
        }

        .cross-sell-card h3 {
          margin: 2px 0 0;
          font-size: 17px;
          line-height: 1.3;
        }

        .cross-sell-price {
          margin-top: 2px;
          color: var(--foreground);
          font-size: 15px;
        }

        .cross-sell-reason {
          margin-top: 8px;
          padding-top: 8px;
          border-top: 1px solid var(--border);
        }

        .cross-sell-reason div {
          display: flex;
          align-items: center;
          gap: 5px;
          color: var(--brand);
          font-size: 9px;
          font-weight: 800;
          letter-spacing: 0.08em;
          text-transform: uppercase;
        }

        .cross-sell-reason p {
          margin: 4px 0 0;
          color: var(--muted);
          font-size: 11px;
          line-height: 1.5;
        }

        .cross-sell-button {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          gap: 6px;
          width: 100%;
          margin-top: 8px;
          padding: 10px 12px;
          border: 1px solid var(--brand);
          border-radius: 8px;
          background: var(--brand);
          color: white;
          cursor: pointer;
          font-size: 11px;
          font-weight: 750;
        }

        .cross-sell-button:disabled {
          cursor: wait;
          opacity: 0.6;
        }

        .cross-sell-success,
        .cross-sell-error {
          display: flex;
          align-items: center;
          gap: 7px;
          padding: 10px 12px;
          font-size: 12px;
        }

        .cross-sell-success {
          color: var(--success);
          background: #f2f9f3;
        }

        .cross-sell-error {
          color: #9b3f35;
          background: #fff4f0;
        }

        @media (max-width: 800px) {
          .cross-sell-grid {
            grid-template-columns: repeat(2, minmax(0, 1fr));
          }
        }

        @media (max-width: 520px) {
          .cross-sell-heading {
            align-items: flex-start;
            flex-direction: column;
          }

          .cross-sell-budget {
            text-align: left;
          }

          .cross-sell-grid {
            grid-template-columns: 1fr;
          }

          .cross-sell-card :global(.product-image) {
            height: 180px !important;
          }
        }
      `}</style>
    </section>
  );
}
