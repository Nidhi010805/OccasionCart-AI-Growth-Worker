import { apiClient } from "@/lib/api/client";

import type {
  AgentCart,
  AgentCartItem,
} from "@/lib/types/agent";


export type CartItemSource =
  | "user"
  | "recommendation"
  | "cross_sell"
  | "recovery";


interface BackendCartItem {
  id?: string;

  product_id: string;

  quantity: number;

  unit_price_paise: number;
  line_total_paise: number;

  // Existing backend response names.
  product_name?: string | null;
  product_sku?: string | null;
  product_category?: string | null;

  // Compatibility with recommendation-style responses.
  name?: string | null;
  sku?: string | null;
  category?: string | null;

  primary_color?: string | null;
  image_url?: string | null;
}


interface BackendCart {
  id: string;
  session_id: string;

  version: number;

  status?: string;

  total_paise: number;

  budget_paise?: number;
  remaining_paise?: number;

  within_budget?: boolean;

  items: BackendCartItem[];
}


function mapCartItem(
  item: BackendCartItem,
): AgentCartItem {
  return {
    product_id: item.product_id,

    sku:
      item.product_sku ??
      item.sku ??
      "",

    name:
      item.product_name ??
      item.name ??
      "Product",

    category:
      item.product_category ??
      item.category ??
      "",

    quantity: item.quantity,

    unit_price_paise:
      item.unit_price_paise,

    line_total_paise:
      item.line_total_paise,

    primary_color:
      item.primary_color ?? null,

    image_url:
      item.image_url ?? null,
  };
}


function mapCart(
  cart: BackendCart,
): AgentCart {
  const budgetPaise =
    cart.budget_paise ?? 0;

  const totalPaise =
    cart.total_paise ?? 0;

  const remainingPaise =
    cart.remaining_paise ??
    Math.max(
      budgetPaise - totalPaise,
      0,
    );

  return {
    session_id: cart.session_id,

    cart_id: cart.id,

    cart_version:
      cart.version,

    total_paise:
      totalPaise,

    budget_paise:
      budgetPaise,

    remaining_paise:
      remainingPaise,

    within_budget:
      cart.within_budget ??
      (
        budgetPaise <= 0 ||
        totalPaise <= budgetPaise
      ),

    items:
      (cart.items ?? []).map(
        mapCartItem,
      ),
  };
}


/**
 * Add one shopper-selected catalog product.
 *
 * Backend remains authoritative for:
 * - price
 * - stock
 * - budget
 * - cart version
 * - approval invalidation
 */
export async function addProductToCart(
  cartId: string,
  productId: string,
  source: CartItemSource = "recommendation",
): Promise<AgentCart> {
  const response =
    await apiClient.post<BackendCart>(
      `/carts/${cartId}/items`,
      {
        product_id: productId,
        quantity: 1,
        source,
      },
    );

  return mapCart(
    response.data,
  );
}


/**
 * Remove a shopper-selected product.
 */
export async function removeProductFromCart(
  cartId: string,
  productId: string,
): Promise<AgentCart> {
  const response =
    await apiClient.delete<BackendCart>(
      `/carts/${cartId}/items/${productId}`,
    );

  return mapCart(
    response.data,
  );
}


/**
 * Replace an already-selected product with another
 * real catalog product.
 *
 * Used when the shopper changes their selection
 * inside the same recommendation category.
 */
export async function replaceProductInCart(
  cartId: string,
  oldProductId: string,
  newProductId: string,
  source: CartItemSource = "recommendation",
): Promise<AgentCart> {
  const response =
    await apiClient.post<BackendCart>(
      `/carts/${cartId}/replace`,
      {
        old_product_id:
          oldProductId,

        new_product_id:
          newProductId,

        quantity: 1,

        source,
      },
    );

  return mapCart(
    response.data,
  );
}


/**
 * Select one recommendation for a category.
 *
 * Current look-builder behaviour:
 *
 * OUTFIT     -> max 1 selected
 * JEWELLERY  -> max 1 selected
 * FOOTWEAR   -> max 1 selected
 * MAKEUP     -> max 1 selected
 * CLUTCH     -> max 1 selected
 * ACCESSORY  -> max 1 selected
 *
 * If another product from the same category is already
 * selected, the existing product is replaced.
 */
export async function selectRecommendation(
  cart: AgentCart,
  product: {
    product_id: string;
    category: string;
  },
): Promise<AgentCart> {
  const alreadySelected =
    cart.items.find(
      (item) =>
        item.product_id ===
        product.product_id,
    );

  if (alreadySelected) {
    return cart;
  }

  const sameCategoryItem =
    cart.items.find(
      (item) =>
        item.category ===
        product.category,
    );

  if (sameCategoryItem) {
    return replaceProductInCart(
      cart.cart_id,
      sameCategoryItem.product_id,
      product.product_id,
      "recommendation",
    );
  }

  return addProductToCart(
    cart.cart_id,
    product.product_id,
    "recommendation",
  );
}


/**
 * Clicking an already-selected recommendation removes it.
 * Clicking a new recommendation selects/replaces it.
 */
export async function toggleRecommendation(
  cart: AgentCart,
  product: {
    product_id: string;
    category: string;
  },
): Promise<AgentCart> {
  const selected =
    cart.items.some(
      (item) =>
        item.product_id ===
        product.product_id,
    );

  if (selected) {
    return removeProductFromCart(
      cart.cart_id,
      product.product_id,
    );
  }

  return selectRecommendation(
    cart,
    product,
  );
}