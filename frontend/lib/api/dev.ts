import {
  apiClient,
} from "./client";


export interface DemoCommerceProduct {
  product_id: string;
  sku: string;
  name: string;
  category: string;

  quantity: number;

  snapshot_price_paise: number;
  current_price_paise: number;

  stock_quantity: number;

  is_active: boolean;
}


export interface DemoCommerceState {
  development_mode: boolean;

  session_id: string;
  cart_id: string;

  cart_version: number;
  cart_status: string;

  cart_total_paise: number;
  budget_paise: number;

  products: DemoCommerceProduct[];
}


export async function getDemoCommerceState(
  sessionId: string
): Promise<DemoCommerceState> {
  const response =
    await apiClient.get<DemoCommerceState>(
      `/dev/sessions/${sessionId}/commerce-state`
    );

  return response.data;
}


export async function simulateOutOfStock(
  productId: string
): Promise<void> {
  await apiClient.post(
    `/dev/products/${productId}/simulate-out-of-stock`
  );
}


export async function restoreProductStock(
  productId: string,
  stockQuantity = 10
): Promise<void> {
  await apiClient.post(
    `/dev/products/${productId}/restore-stock`,
    null,
    {
      params: {
        stock_quantity:
          stockQuantity,
      },
    }
  );
}


export async function simulatePriceChange(
  productId: string,
  newPricePaise: number
): Promise<void> {
  await apiClient.post(
    `/dev/products/${productId}/simulate-price-change`,
    null,
    {
      params: {
        new_price_paise:
          newPricePaise,
      },
    }
  );
}