"use client";

import {
  useMemo,
  useState,
} from "react";

import {
  Check,
  IndianRupee,
  Loader2,
  ShoppingBag,
  Sparkles,
} from "lucide-react";

import ProductCard from "@/components/products/product-card";
import type {
  AgentCart,
  CompleteLookPlan,
  PlannedProduct,
} from "@/lib/types/agent";

import {
  selectRecommendation,
} from "@/lib/api/cart";

import { useShoppingStore } from "@/store/shopping-store";


interface CompleteLookProps {
  plan: CompleteLookPlan;
}


const CATEGORY_ORDER = [
  "OUTFIT",
  "JEWELLERY",
  "FOOTWEAR",
  "MAKEUP",
  "CLUTCH",
  "ACCESSORY",
];


const CATEGORY_COPY: Record<
  string,
  {
    eyebrow: string;
    title: string;
    description: string;
  }
> = {
  OUTFIT: {
    eyebrow: "Start with the hero piece",
    title: "Choose your outfit",
    description:
      "Pick the outfit you love. Your other recommendations will feel more intentional around this choice.",
  },

  JEWELLERY: {
    eyebrow: "Pair the details",
    title: "Choose your jewellery",
    description:
      "Select the jewellery that best complements your outfit and occasion.",
  },

  FOOTWEAR: {
    eyebrow: "Finish the silhouette",
    title: "Choose your footwear",
    description:
      "Explore comfortable and occasion-ready footwear within your remaining budget.",
  },

  MAKEUP: {
    eyebrow: "Beauty pairing",
    title: "Choose your makeup",
    description:
      "Add a beauty pick that works with the overall palette of your look.",
  },

  CLUTCH: {
    eyebrow: "Optional finishing touch",
    title: "Choose a clutch",
    description:
      "Complete the look with a practical accessory, or skip it if you prefer.",
  },

  ACCESSORY: {
    eyebrow: "Optional extra",
    title: "Choose an accessory",
    description:
      "Add one more detail only if it improves the look and still fits your budget.",
  },
};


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
  ).format(
    Math.max(0, paise) / 100,
  );
}


function normalize(
  value?: string | null,
) {
  return (
    value
      ?.trim()
      .toLowerCase() ?? ""
  );
}


function getSelectedOutfit(
  cart: AgentCart | null,
) {
  if (!cart) {
    return null;
  }

  return (
    cart.items.find(
      (item) =>
        String(
          item.category,
        ).toUpperCase() ===
        "OUTFIT",
    ) ?? null
  );
}


function pairingScore(
  product: PlannedProduct,
  outfitColor?: string | null,
) {
  if (!outfitColor) {
    return 0;
  }

  const outfit =
    normalize(outfitColor);

  const productColor =
    normalize(
      product.primary_color,
    );

  if (!productColor) {
    return 0;
  }

  if (
    productColor === outfit
  ) {
    return 5;
  }

  const neutrals = [
    "black",
    "white",
    "ivory",
    "cream",
    "beige",
    "nude",
    "gold",
    "golden",
    "silver",
    "metallic",
    "tan",
  ];

  if (
    neutrals.includes(
      productColor,
    )
  ) {
    return 4;
  }

  const pairings: Record<
    string,
    string[]
  > = {
    black: [
      "gold",
      "golden",
      "silver",
      "red",
      "maroon",
      "nude",
      "beige",
    ],

    white: [
      "gold",
      "golden",
      "silver",
      "pink",
      "blue",
      "green",
      "black",
    ],

    ivory: [
      "gold",
      "golden",
      "beige",
      "nude",
      "maroon",
      "green",
    ],

    cream: [
      "gold",
      "golden",
      "brown",
      "beige",
      "maroon",
      "green",
    ],

    red: [
      "gold",
      "golden",
      "black",
      "nude",
      "beige",
      "maroon",
    ],

    maroon: [
      "gold",
      "golden",
      "black",
      "beige",
      "nude",
      "cream",
    ],

    pink: [
      "silver",
      "gold",
      "golden",
      "white",
      "nude",
      "beige",
    ],

    blue: [
      "silver",
      "gold",
      "golden",
      "white",
      "nude",
      "beige",
    ],

    navy: [
      "silver",
      "gold",
      "golden",
      "white",
      "nude",
      "beige",
    ],

    green: [
      "gold",
      "golden",
      "beige",
      "nude",
      "maroon",
      "cream",
    ],

    lavender: [
      "silver",
      "white",
      "nude",
      "beige",
      "pink",
    ],

    purple: [
      "silver",
      "gold",
      "golden",
      "black",
      "nude",
    ],

    yellow: [
      "gold",
      "golden",
      "white",
      "green",
      "brown",
    ],

    orange: [
      "gold",
      "golden",
      "brown",
      "beige",
      "cream",
    ],
  };

  const matches =
    pairings[outfit] ?? [];

  if (
    matches.includes(
      productColor,
    )
  ) {
    return 3;
  }

  return 1;
}


function pairingNote(
  product: PlannedProduct,
  outfitColor?: string | null,
) {
  if (!outfitColor) {
    return null;
  }

  const score =
    pairingScore(
      product,
      outfitColor,
    );

  if (score >= 5) {
    return `Tonal pairing with ${outfitColor}`;
  }

  if (score >= 3) {
    return `Pairs with ${outfitColor}`;
  }

  return "Versatile pairing";
}


export default function CompleteLook({
  plan,
}: CompleteLookProps) {
  const cart =
    useShoppingStore(
      (state) => state.cart,
    );

  const setCart =
    useShoppingStore(
      (state) => state.setCart,
    );

  const [busyProductId, setBusyProductId] =
    useState<string | null>(
      null,
    );

  const [error, setError] =
    useState<string | null>(
      null,
    );


  const recommendations =
    useMemo(() => {
      if (
        plan.recommendations?.length
      ) {
        return plan.recommendations;
      }

      /*
       * Backwards compatibility with
       * older planner responses.
       */
      return [
        ...(plan.products ?? []),
        ...(plan.alternatives ?? []),
      ];
    }, [plan]);


  const selectedOutfit =
    useMemo(
      () =>
        getSelectedOutfit(
          cart,
        ),
      [cart],
    );


  const outfitColor =
    selectedOutfit?.primary_color ??
    null;


  const grouped =
    useMemo(() => {
      const groups: Record<
        string,
        PlannedProduct[]
      > = {};

      for (
        const product
        of recommendations
      ) {
        const category =
          String(
            product.category,
          ).toUpperCase();

        if (!groups[category]) {
          groups[category] = [];
        }

        groups[category].push(
          product,
        );
      }

      /*
       * Once an outfit is selected,
       * reorder pairing categories
       * using only grounded catalog
       * colour metadata.
       *
       * No fake rating / popularity /
       * conversion score is used.
       */
      if (outfitColor) {
        for (
          const category
          of Object.keys(groups)
        ) {
          if (
            category ===
            "OUTFIT"
          ) {
            continue;
          }

          groups[category] =
            [...groups[category]]
              .sort(
                (
                  left,
                  right,
                ) => {
                  const rightScore =
                    pairingScore(
                      right,
                      outfitColor,
                    );

                  const leftScore =
                    pairingScore(
                      left,
                      outfitColor,
                    );

                  if (
                    rightScore !==
                    leftScore
                  ) {
                    return (
                      rightScore -
                      leftScore
                    );
                  }

                  return (
                    left.price_paise -
                    right.price_paise
                  );
                },
              );
        }
      }

      return groups;
    }, [
      recommendations,
      outfitColor,
    ]);


  const categories =
    useMemo(() => {
      return CATEGORY_ORDER.filter(
        (category) =>
          (
            grouped[category]
              ?.length ?? 0
          ) > 0,
      );
    }, [grouped]);


  const selectedProductIds =
    useMemo(
      () =>
        new Set(
          cart?.items.map(
            (item) =>
              item.product_id,
          ) ?? [],
        ),
      [cart],
    );


  const selectedByCategory =
    useMemo(() => {
      const result =
        new Map<
          string,
          string
        >();

      for (
        const item
        of cart?.items ?? []
      ) {
        result.set(
          String(
            item.category,
          ).toUpperCase(),
          item.product_id,
        );
      }

      return result;
    }, [cart]);


  const handleSelect =
    async (
      product: PlannedProduct,
    ) => {
      if (!cart) {
        setError(
          "Your shopping cart is not ready yet. Please return to the shop and create the look again.",
        );

        return;
      }

      setError(null);

      setBusyProductId(
        product.product_id,
      );

      try {
        const updatedCart =
          await selectRecommendation(
            cart,
            {
              product_id:
                product.product_id,

              category:
                String(
                  product.category,
                ).toUpperCase(),
            },
          );

        setCart(
          updatedCart,
        );
      } catch (err) {
        console.error(
          "Failed to select recommendation",
          err,
        );

        setError(
          "We could not update this selection. The product may have changed, gone out of stock, or exceeded the available budget.",
        );
      } finally {
        setBusyProductId(
          null,
        );
      }
    };


  if (
    recommendations.length ===
    0
  ) {
    return (
      <section className="empty-state">
        <Sparkles size={24} />

        <h2>
          No recommendations yet
        </h2>

        <p>
          Try describing the
          occasion, budget and the
          kind of outfit you want.
        </p>

        <style jsx>{`
          .empty-state {
            padding: 44px 24px;

            border: 1px solid
              var(--border);
            border-radius: 18px;

            text-align: center;

            color: var(--muted);
            background:
              var(--surface-strong);
          }

          h2 {
            margin:
              12px 0 7px;

            color:
              var(--foreground);

            font-family:
              Georgia,
              "Times New Roman",
              serif;
          }

          p {
            margin: 0;
          }
        `}</style>
      </section>
    );
  }


  const total =
    cart?.total_paise ?? 0;

  const budget =
    cart?.budget_paise ??
    plan.budget_paise ??
    0;

  const remaining =
    cart?.remaining_paise ??
    Math.max(
      0,
      budget - total,
    );

  const budgetPercent =
    budget > 0
      ? Math.min(
          100,
          Math.max(
            0,
            (total / budget) *
              100,
          ),
        )
      : 0;


  return (
    <div className="builder">
      <section className="budget-panel">
        <div className="budget-heading">
          <div>
            <span className="eyebrow">
              Live look budget
            </span>

            <h2>
              Build the look your way
            </h2>

            <p>
              AI recommends.
              You decide what enters
              the cart.
            </p>
          </div>

          <div className="budget-total">
            <span>
              Selected
            </span>

            <strong>
              {formatMoney(
                total,
              )}
            </strong>

            <small>
              of{" "}
              {formatMoney(
                budget,
              )}
            </small>
          </div>
        </div>

        <div
          className="budget-track"
          aria-label="Budget used"
        >
          <div
            className="budget-fill"
            style={{
              width:
                `${budgetPercent}%`,
            }}
          />
        </div>

        <div className="budget-meta">
          <span>
            <IndianRupee
              size={13}
            />

            {formatMoney(
              remaining,
            )}{" "}
            remaining
          </span>

          <span>
            {cart?.items.length ??
              0}{" "}
            piece
            {(cart?.items.length ??
              0) === 1
              ? ""
              : "s"}{" "}
            selected
          </span>
        </div>
      </section>


      {error && (
        <div
          className="error-box"
          role="alert"
        >
          {error}
        </div>
      )}


      {selectedOutfit && (
        <section className="pairing-banner">
          <div className="pairing-icon">
            <Sparkles
              size={18}
            />
          </div>

          <div>
            <span>
              Pairing mode active
            </span>

            <strong>
              Recommendations are
              now prioritised around{" "}
              {selectedOutfit.name}
              {outfitColor
                ? ` in ${outfitColor}`
                : ""}
              .
            </strong>
          </div>
        </section>
      )}


      <div className="category-stack">
        {categories.map(
          (
            category,
            categoryIndex,
          ) => {
            const copy =
              CATEGORY_COPY[
                category
              ] ?? {
                eyebrow:
                  "Curated options",
                title:
                  category,
                description:
                  "Choose the option that works best for your look.",
              };

            const products =
              (
                grouped[
                  category
                ] ?? []
              ).slice(
                0,
                8,
              );

            const selectedId =
              selectedByCategory.get(
                category,
              );

            const outfitFirst =
              category ===
              "OUTFIT";

            return (
              <section
                className="category-section"
                key={category}
              >
                <div className="section-heading">
                  <div className="step">
                    {String(
                      categoryIndex +
                        1,
                    ).padStart(
                      2,
                      "0",
                    )}
                  </div>

                  <div className="heading-copy">
                    <span className="eyebrow">
                      {
                        copy.eyebrow
                      }
                    </span>

                    <h2>
                      {
                        copy.title
                      }
                    </h2>

                    <p>
                      {
                        copy.description
                      }
                    </p>
                  </div>

                  {selectedId && (
                    <div className="category-selected">
                      <Check
                        size={14}
                      />
                      Chosen
                    </div>
                  )}
                </div>

                {!outfitFirst &&
                  grouped.OUTFIT
                    ?.length >
                    0 &&
                  !selectedOutfit && (
                    <div className="outfit-hint">
                      <Sparkles
                        size={15}
                      />

                      Choose an
                      outfit first
                      for smarter
                      colour-based
                      pairing.
                    </div>
                  )}

                <div className="product-grid">
                  {products.map(
                    (
                      product,
                    ) => {
                      const selected =
                        selectedProductIds.has(
                          product.product_id,
                        );

                      return (
                        <ProductCard
                          key={
                            product.product_id
                          }
                          product={
                            product
                          }
                          selected={
                            selected
                          }
                          busy={
                            busyProductId ===
                            product.product_id
                          }
                          actionLabel={
                            selectedId
                              ? "Choose Instead"
                              : "Add to Look"
                          }
                          pairingNote={
                            category !==
                              "OUTFIT"
                              ? pairingNote(
                                  product,
                                  outfitColor,
                                )
                              : null
                          }
                          onSelect={
                            handleSelect
                          }
                        />
                      );
                    },
                  )}
                </div>
              </section>
            );
          },
        )}
      </div>


      {(cart?.items.length ??
        0) > 0 && (
        <section className="selection-summary">
          <div className="summary-heading">
            <div>
              <span className="eyebrow">
                Your choices
              </span>

              <h2>
                Selected look
              </h2>
            </div>

            <ShoppingBag
              size={22}
            />
          </div>

          <div className="summary-items">
            {cart?.items.map(
              (item) => (
                <div
                  className="summary-row"
                  key={
                    item.product_id
                  }
                >
                  <div>
                    <span>
                      {String(
                        item.category,
                      )
                        .replaceAll(
                          "_",
                          " ",
                        )
                        .toLowerCase()}
                    </span>

                    <strong>
                      {item.name}
                    </strong>
                  </div>

                  <b>
                    {formatMoney(
                      item.line_total_paise,
                    )}
                  </b>
                </div>
              ),
            )}
          </div>

          <div className="summary-total">
            <span>
              Current cart
            </span>

            <strong>
              {formatMoney(
                total,
              )}
            </strong>
          </div>

          <p className="consent-note">
            Nothing is approved
            yet. You will review
            and explicitly approve
            this exact cart before
            checkout.
          </p>
        </section>
      )}


      {busyProductId && (
        <div
          className="saving-indicator"
          aria-live="polite"
        >
          <Loader2
            size={15}
            className="spin"
          />
          Updating your look...
        </div>
      )}


      <style jsx>{`
        .builder {
          display: grid;
          gap: 28px;
        }

        .budget-panel {
          padding: 22px;

          border: 1px solid
            var(--border);
          border-radius: 18px;

          background:
            var(--surface-strong);

          box-shadow:
            var(--shadow-soft);
        }

        .budget-heading {
          display: flex;
          justify-content:
            space-between;
          align-items:
            flex-start;

          gap: 24px;
        }

        .eyebrow {
          display: block;

          margin-bottom: 7px;

          color:
            var(--brand);

          font-size: 10px;
          font-weight: 800;
          letter-spacing:
            0.12em;
          text-transform:
            uppercase;
        }

        h2 {
          margin: 0;

          color:
            var(--foreground);

          font-family:
            Georgia,
            "Times New Roman",
            serif;

          font-size: 25px;
          font-weight: 600;
        }

        .budget-heading p,
        .heading-copy p {
          margin:
            7px 0 0;

          color:
            var(--muted);

          font-size: 13px;
          line-height: 1.55;
        }

        .budget-total {
          flex-shrink: 0;

          text-align: right;
        }

        .budget-total span,
        .budget-total small {
          display: block;

          color:
            var(--muted);

          font-size: 11px;
        }

        .budget-total strong {
          display: block;

          margin:
            3px 0;

          color:
            var(--brand);

          font-family:
            Georgia,
            "Times New Roman",
            serif;

          font-size: 24px;
        }

        .budget-track {
          height: 8px;

          margin-top: 20px;

          overflow: hidden;

          border-radius:
            999px;

          background:
            var(--brand-soft);
        }

        .budget-fill {
          height: 100%;

          border-radius:
            inherit;

          background:
            var(--brand);

          transition:
            width 250ms ease;
        }

        .budget-meta {
          display: flex;
          justify-content:
            space-between;
          align-items: center;

          gap: 16px;

          margin-top: 10px;

          color:
            var(--muted);

          font-size: 11px;
          font-weight: 650;
        }

        .budget-meta span {
          display: flex;
          align-items: center;
          gap: 4px;
        }

        .error-box {
          padding:
            13px 15px;

          border: 1px solid
            #e9c9c9;
          border-radius: 12px;

          color: #842f2f;
          background:
            #fff5f5;

          font-size: 13px;
          line-height: 1.5;
        }

        .pairing-banner {
          display: flex;
          align-items: center;

          gap: 12px;

          padding:
            14px 16px;

          border: 1px solid
            #ead9c0;
          border-radius: 14px;

          background:
            #fbf5eb;
        }

        .pairing-icon {
          width: 36px;
          height: 36px;

          display: grid;
          place-items: center;

          flex-shrink: 0;

          border-radius: 50%;

          color:
            var(--gold);

          background:
            white;
        }

        .pairing-banner span,
        .pairing-banner strong {
          display: block;
        }

        .pairing-banner span {
          margin-bottom: 3px;

          color:
            var(--gold);

          font-size: 9px;
          font-weight: 800;
          letter-spacing:
            0.1em;
          text-transform:
            uppercase;
        }

        .pairing-banner strong {
          color:
            var(--foreground);

          font-size: 12px;
          line-height: 1.5;
        }

        .category-stack {
          display: grid;
          gap: 44px;
        }

        .category-section {
          min-width: 0;
        }

        .section-heading {
          display: flex;
          align-items:
            flex-start;

          gap: 14px;

          margin-bottom: 18px;
        }

        .step {
          width: 36px;
          height: 36px;

          display: grid;
          place-items: center;

          flex-shrink: 0;

          border: 1px solid
            var(--border);
          border-radius: 50%;

          color:
            var(--brand);

          background:
            var(--surface-strong);

          font-family:
            Georgia,
            "Times New Roman",
            serif;

          font-size: 12px;
          font-weight: 700;
        }

        .heading-copy {
          flex: 1;
        }

        .category-selected {
          display: inline-flex;
          align-items: center;

          gap: 5px;

          padding:
            7px 10px;

          border-radius:
            999px;

          color:
            var(--success);

          background:
            #edf7f0;

          font-size: 10px;
          font-weight: 750;
        }

        .outfit-hint {
          display: flex;
          align-items: center;

          gap: 7px;

          margin:
            -4px 0 14px
            50px;

          color:
            var(--muted);

          font-size: 11px;
        }

        .product-grid {
          display: grid;

          grid-template-columns:
            repeat(
              4,
              minmax(
                0,
                1fr
              )
            );

          gap: 16px;
        }

        .selection-summary {
          padding: 22px;

          border: 1px solid
            rgba(
              91,
              15,
              34,
              0.18
            );
          border-radius: 18px;

          background:
            var(--surface-strong);

          box-shadow:
            var(--shadow-soft);
        }

        .summary-heading {
          display: flex;
          align-items: center;
          justify-content:
            space-between;

          color:
            var(--brand);
        }

        .summary-items {
          display: grid;

          margin-top: 17px;

          border-top:
            1px solid
            var(--border);
        }

        .summary-row {
          display: flex;
          align-items: center;
          justify-content:
            space-between;

          gap: 18px;

          padding:
            12px 0;

          border-bottom:
            1px solid
            var(--border);
        }

        .summary-row span,
        .summary-row strong {
          display: block;
        }

        .summary-row span {
          margin-bottom: 3px;

          color:
            var(--muted);

          font-size: 9px;
          font-weight: 750;
          letter-spacing:
            0.08em;
          text-transform:
            uppercase;
        }

        .summary-row strong {
          color:
            var(--foreground);

          font-size: 12px;
        }

        .summary-row b {
          flex-shrink: 0;

          color:
            var(--brand);

          font-size: 12px;
        }

        .summary-total {
          display: flex;
          justify-content:
            space-between;

          gap: 20px;

          padding-top: 15px;

          color:
            var(--foreground);

          font-size: 13px;
        }

        .summary-total strong {
          color:
            var(--brand);

          font-size: 17px;
        }

        .consent-note {
          margin:
            14px 0 0;
          padding:
            11px 12px;

          border-radius: 10px;

          color:
            var(--muted);

          background:
            var(--brand-soft);

          font-size: 11px;
          line-height: 1.5;
        }

        .saving-indicator {
          position: fixed;
          right: 20px;
          bottom: 20px;

          z-index: 50;

          display: flex;
          align-items: center;

          gap: 7px;

          padding:
            10px 13px;

          border: 1px solid
            var(--border);
          border-radius: 999px;

          color:
            var(--foreground);

          background:
            var(--surface-strong);

          box-shadow:
            var(--shadow-soft);

          font-size: 11px;
          font-weight: 700;
        }

        .saving-indicator
          :global(.spin) {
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
          max-width: 1150px
        ) {
          .product-grid {
            grid-template-columns:
              repeat(
                3,
                minmax(
                  0,
                  1fr
                )
              );
          }
        }

        @media (
          max-width: 850px
        ) {
          .product-grid {
            grid-template-columns:
              repeat(
                2,
                minmax(
                  0,
                  1fr
                )
              );
          }
        }

        @media (
          max-width: 600px
        ) {
          .budget-heading {
            display: block;
          }

          .budget-total {
            margin-top: 16px;

            text-align: left;
          }

          .budget-meta {
            align-items:
              flex-start;
            flex-direction:
              column;

            gap: 6px;
          }

          .section-heading {
            flex-wrap: wrap;
          }

          .category-selected {
            margin-left: 50px;
          }

          .outfit-hint {
            margin-left: 0;
          }

          .product-grid {
            grid-template-columns:
              minmax(
                0,
                1fr
              );
          }
        }
      `}</style>
    </div>
  );
}