import { apiClient } from "./client";

import type {
  CheckoutValidation,
  RazorpayOrder,
} from "@/lib/types/checkout";

import type {
  
  RecoveryApplyResponse,
  RecoveryPlan,
} from "@/lib/types/checkout";

export async function validateCheckout(
  cartId: string
): Promise<CheckoutValidation> {
  const response =
    await apiClient.post<CheckoutValidation>(
      `/checkout/validate/${cartId}`
    );

  return response.data;
}

export async function createCheckoutOrder(
  cartId: string
): Promise<RazorpayOrder> {
  const response =
    await apiClient.post<RazorpayOrder>(
      `/checkout/create-order/${cartId}`
    );

  return response.data;
}

export async function getRecoveryPlan(
  cartId: string
): Promise<RecoveryPlan> {
  const response =
    await apiClient.get<RecoveryPlan>(
      `/checkout/recovery/${cartId}`
    );

  return response.data;
}

export async function applyRecovery(
  cartId: string,
  oldProductId: string,
  replacementProductId: string
): Promise<RecoveryApplyResponse> {
  const response =
    await apiClient.post<RecoveryApplyResponse>(
      `/checkout/recovery/${cartId}/apply`,
      {
        old_product_id:
          oldProductId,

        replacement_product_id:
          replacementProductId,
      }
    );

  return response.data;
}