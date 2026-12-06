import { apiClient } from "./client";

import type { Approval } from "@/lib/types/checkout";

export async function approveCart(
  cartId: string
): Promise<Approval> {
  const response =
    await apiClient.post<Approval>(
      `/carts/${cartId}/approve`
    );

  return response.data;
}

export async function getCartApproval(
  cartId: string
): Promise<Approval> {
  const response =
    await apiClient.get<Approval>(
      `/carts/${cartId}/approval`
    );

  return response.data;
}