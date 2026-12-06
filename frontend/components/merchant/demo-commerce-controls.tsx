"use client";

import {
  useEffect,
  useMemo,
  useState,
} from "react";

import {
  AlertTriangle,
  Box,
  CircleDollarSign,
  FlaskConical,
  LoaderCircle,
  RefreshCcw,
  RotateCcw,
} from "lucide-react";

import {
  getDemoCommerceState,
  restoreProductStock,
  simulateOutOfStock,
  simulatePriceChange,
  type DemoCommerceState,
} from "@/lib/api/dev";

import {
  formatINR,
} from "@/lib/utils/currency";


export function DemoCommerceControls({
  sessionId,
  onChanged,
}: {
  sessionId: string;
  onChanged?: (
    () => void | Promise<void>
  );
}) {
  const [
    state,
    setState,
  ] =
    useState<DemoCommerceState | null>(
      null
    );

  const [
    selectedId,
    setSelectedId,
  ] = useState("");

  const [
    loading,
    setLoading,
  ] = useState(true);

  const [
    busy,
    setBusy,
  ] =
    useState<string | null>(
      null
    );

  const [
    message,
    setMessage,
  ] =
    useState<string | null>(
      null
    );

  const [
    unavailable,
    setUnavailable,
  ] = useState(false);


  async function load() {
    try {
      const result =
        await getDemoCommerceState(
          sessionId
        );

      setState(result);

      setUnavailable(false);

      setSelectedId(
        (current) => {
          if (
            current &&
            result.products.some(
              (product) =>
                product.product_id ===
                current
            )
          ) {
            return current;
          }

          return (
            result.products[0]
              ?.product_id ??
            ""
          );
        }
      );
    } catch {
      /*
       * Backend intentionally returns
       * 404 outside development mode.
       *
       * In production we simply hide
       * this demo control panel.
       */
      setUnavailable(true);
    } finally {
      setLoading(false);
    }
  }


  useEffect(() => {
    void load();
  }, [sessionId]);


  const selected =
    useMemo(
      () =>
        state?.products.find(
          (product) =>
            product.product_id ===
            selectedId
        ) ?? null,
      [
        state,
        selectedId,
      ]
    );


  async function runAction(
    key: string,
    action: () => Promise<void>,
    successMessage: string
  ) {
    setBusy(key);
    setMessage(null);

    try {
      await action();

      await load();

      await onChanged?.();

      setMessage(
        successMessage
      );
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : "Demo action failed."
      );
    } finally {
      setBusy(null);
    }
  }


  if (unavailable) {
    return null;
  }


  if (loading) {
    return (
      <section className="demo-controls demo-controls-loading">
        <LoaderCircle
          className="demo-spin"
          size={18}
        />

        Loading demo controls…

        <DemoStyles />
      </section>
    );
  }


  if (
    !state ||
    !state.products.length
  ) {
    return null;
  }


  const priceChanged =
    selected != null &&
    selected
      .current_price_paise !==
      selected
        .snapshot_price_paise;


  return (
    <section className="demo-controls">

      <div className="demo-head">
        <div>
          <div className="demo-chip">
            <FlaskConical
              size={13}
            />

            DEMO / TEST MODE
          </div>

          <h2>
            Failure Simulator
          </h2>

          <p>
            Change the same live catalog
            state that checkout validation
            reads, then demonstrate a real
            blocked checkout and recovery.
          </p>
        </div>


        <button
          className="demo-icon-button"
          onClick={() =>
            void load()
          }
          disabled={
            Boolean(busy)
          }
          aria-label={
            "Refresh demo state"
          }
        >
          <RefreshCcw
            size={15}
          />
        </button>
      </div>


      <div className="demo-grid">

        <label className="demo-field">
          <span>
            PRODUCT
          </span>

          <select
            value={
              selectedId
            }
            onChange={(
              event
            ) =>
              setSelectedId(
                event.target.value
              )
            }
            disabled={
              Boolean(busy)
            }
          >
            {state.products.map(
              (product) => (
                <option
                  value={
                    product.product_id
                  }
                  key={
                    product.product_id
                  }
                >
                  {product.name}
                  {" · "}
                  {product.sku}
                </option>
              )
            )}
          </select>
        </label>


        {selected && (
          <div className="demo-product-state">

            <div>
              <span>
                LIVE STOCK
              </span>

              <strong>
                {
                  selected
                    .stock_quantity
                }
              </strong>
            </div>


            <div>
              <span>
                CART PRICE
              </span>

              <strong>
                {formatINR(
                  selected
                    .snapshot_price_paise
                )}
              </strong>
            </div>


            <div>
              <span>
                LIVE PRICE
              </span>

              <strong>
                {formatINR(
                  selected
                    .current_price_paise
                )}
              </strong>
            </div>

          </div>
        )}

      </div>


      {selected && (
        <div className="demo-actions">

          {/* STOCK FAILURE */}

          <div className="demo-action-card">

            <div className="demo-action-copy">
              <Box
                size={17}
              />

              <div>
                <strong>
                  Stock failure
                </strong>

                <span>
                  Checkout will detect
                  PRODUCT_OUT_OF_STOCK.
                </span>
              </div>
            </div>


            <div className="demo-button-row">

              <button
                className="demo-danger-button"
                disabled={
                  Boolean(busy) ||
                  selected
                    .stock_quantity ===
                    0
                }
                onClick={() =>
                  void runAction(
                    "stock-out",
                    () =>
                      simulateOutOfStock(
                        selected
                          .product_id
                      ),
                    `${selected.name} is now out of stock. Open shopper checkout to trigger the real validation failure.`
                  )
                }
              >
                {busy ===
                "stock-out" ? (
                  <LoaderCircle
                    className="demo-spin"
                    size={14}
                  />
                ) : (
                  <AlertTriangle
                    size={14}
                  />
                )}

                Simulate Out of Stock
              </button>


              <button
                className="demo-secondary-button"
                disabled={
                  Boolean(busy)
                }
                onClick={() =>
                  void runAction(
                    "stock-restore",
                    () =>
                      restoreProductStock(
                        selected
                          .product_id,
                        Math.max(
                          10,
                          selected
                            .quantity
                        )
                      ),
                    `${selected.name} stock restored.`
                  )
                }
              >
                <RotateCcw
                  size={14}
                />

                Restore Stock
              </button>

            </div>
          </div>


          {/* PRICE FAILURE */}

          <div className="demo-action-card">

            <div className="demo-action-copy">
              <CircleDollarSign
                size={17}
              />

              <div>
                <strong>
                  Price-change failure
                </strong>

                <span>
                  Checkout compares live
                  price with the cart
                  snapshot.
                </span>
              </div>
            </div>


            <div className="demo-button-row">

              <button
                className="demo-primary-button"
                disabled={
                  Boolean(busy)
                }
                onClick={() => {
                  const changedPrice =
                    Math.max(
                      selected
                        .snapshot_price_paise +
                        10000,
                      Math.round(
                        selected
                          .snapshot_price_paise *
                          1.1
                      )
                    );

                  void runAction(
                    "price-change",
                    () =>
                      simulatePriceChange(
                        selected
                          .product_id,
                        changedPrice
                      ),
                    `${selected.name} live price changed. Checkout will block before any payment order is created.`
                  );
                }}
              >
                {busy ===
                "price-change" ? (
                  <LoaderCircle
                    className="demo-spin"
                    size={14}
                  />
                ) : (
                  <CircleDollarSign
                    size={14}
                  />
                )}

                Simulate Price +10%
              </button>


              <button
                className="demo-secondary-button"
                disabled={
                  Boolean(busy) ||
                  !priceChanged
                }
                onClick={() =>
                  void runAction(
                    "price-restore",
                    () =>
                      simulatePriceChange(
                        selected
                          .product_id,
                        selected
                          .snapshot_price_paise
                      ),
                    `${selected.name} live price restored to the cart snapshot.`
                  )
                }
              >
                <RotateCcw
                  size={14}
                />

                Restore Price
              </button>

            </div>
          </div>

        </div>
      )}


      <div className="demo-note">
        <strong>
          Judge demo:
        </strong>{" "}
        simulate a failure here,
        return to the shopper checkout,
        let server validation block
        payment, open recovery, choose
        a replacement, and approve the
        new cart version again.
      </div>


      {message && (
        <div className="demo-message">
          {message}
        </div>
      )}


      <DemoStyles />
    </section>
  );
}


function DemoStyles() {
  return (
    <style jsx global>{`
      .demo-controls {
        margin-top: 24px;
        padding: 20px;
        border:
          1px solid #e7d4d9;
        border-radius: 16px;
        background: #fffaf8;
        box-shadow:
          0 10px 30px
          rgba(
            84,
            16,
            35,
            0.045
          );
      }

      .demo-controls-loading {
        display: flex;
        align-items: center;
        gap: 9px;
        color: var(--muted);
        font-size: 12px;
      }

      .demo-head {
        display: flex;
        align-items:
          flex-start;
        justify-content:
          space-between;
        gap: 18px;
      }

      .demo-chip {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        color: #8a5a12;
        font-size: 9px;
        font-weight: 900;
        letter-spacing:
          0.11em;
      }

      .demo-head h2 {
        margin: 7px 0 4px;
        color: #541023;
        font-family:
          Georgia,
          "Times New Roman",
          serif;
        font-size: 23px;
        font-weight: 500;
      }

      .demo-head p {
        max-width: 660px;
        margin: 0;
        color: var(--muted);
        font-size: 11px;
        line-height: 1.6;
      }

      .demo-icon-button {
        width: 36px;
        height: 36px;
        display: grid;
        place-items: center;
        flex-shrink: 0;
        border:
          1px solid
          var(--border);
        border-radius: 9px;
        background: white;
        color: var(--brand);
        cursor: pointer;
      }

      .demo-grid {
        display: grid;
        grid-template-columns:
          minmax(
            220px,
            1fr
          )
          minmax(
            0,
            1.4fr
          );
        gap: 14px;
        margin-top: 18px;
      }

      .demo-field {
        display: grid;
        gap: 7px;
      }

      .demo-field > span,
      .demo-product-state span {
        color: var(--muted);
        font-size: 8px;
        font-weight: 900;
        letter-spacing:
          0.09em;
      }

      .demo-field select {
        width: 100%;
        min-height: 42px;
        padding: 0 11px;
        border:
          1px solid
          var(--border);
        border-radius: 9px;
        background: white;
        color: #541023;
        font-size: 11px;
      }

      .demo-product-state {
        display: grid;
        grid-template-columns:
          repeat(
            3,
            minmax(
              0,
              1fr
            )
          );
        gap: 8px;
      }

      .demo-product-state > div {
        padding:
          10px 11px;
        border:
          1px solid
          var(--border);
        border-radius: 9px;
        background: white;
      }

      .demo-product-state strong {
        display: block;
        margin-top: 4px;
        color: #541023;
        font-size: 12px;
      }

      .demo-actions {
        display: grid;
        grid-template-columns:
          repeat(
            2,
            minmax(
              0,
              1fr
            )
          );
        gap: 12px;
        margin-top: 14px;
      }

      .demo-action-card {
        padding: 14px;
        border:
          1px solid
          var(--border);
        border-radius: 11px;
        background: white;
      }

      .demo-action-copy {
        display: flex;
        align-items:
          flex-start;
        gap: 9px;
        color: var(--brand);
      }

      .demo-action-copy strong,
      .demo-action-copy span {
        display: block;
      }

      .demo-action-copy strong {
        font-size: 11px;
      }

      .demo-action-copy span {
        margin-top: 3px;
        color: var(--muted);
        font-size: 9px;
        line-height: 1.45;
      }

      .demo-button-row {
        display: flex;
        flex-wrap: wrap;
        gap: 7px;
        margin-top: 13px;
      }

      .demo-danger-button,
      .demo-primary-button,
      .demo-secondary-button {
        min-height: 34px;
        padding: 0 10px;
        display: inline-flex;
        align-items: center;
        justify-content:
          center;
        gap: 6px;
        border-radius: 8px;
        cursor: pointer;
        font-size: 9px;
        font-weight: 800;
      }

      .demo-danger-button {
        border:
          1px solid
          #e1b8c1;
        background: #fff5f6;
        color: #8d2139;
      }

      .demo-primary-button {
        border:
          1px solid
          var(--brand);
        background:
          var(--brand);
        color: white;
      }

      .demo-secondary-button {
        border:
          1px solid
          var(--border);
        background: white;
        color: var(--brand);
      }

      .demo-danger-button:disabled,
      .demo-primary-button:disabled,
      .demo-secondary-button:disabled,
      .demo-icon-button:disabled {
        cursor: not-allowed;
        opacity: 0.45;
      }

      .demo-note,
      .demo-message {
        margin-top: 13px;
        padding:
          10px 12px;
        border-radius: 9px;
        font-size: 9px;
        line-height: 1.55;
      }

      .demo-note {
        background: #f8f2eb;
        color: #705d4f;
      }

      .demo-message {
        border:
          1px solid
          #dfcbd0;
        background: #fbf3f5;
        color: #6d1b31;
      }

      .demo-spin {
        animation:
          demo-spin
          0.85s linear
          infinite;
      }

      @keyframes demo-spin {
        to {
          transform:
            rotate(360deg);
        }
      }

      @media (
        max-width: 760px
      ) {
        .demo-grid,
        .demo-actions {
          grid-template-columns:
            1fr;
        }
      }

      @media (
        max-width: 520px
      ) {
        .demo-controls {
          padding: 16px;
        }

        .demo-product-state {
          grid-template-columns:
            1fr;
        }

        .demo-button-row
          > button {
          width: 100%;
        }
      }
    `}</style>
  );
}