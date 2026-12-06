import { apiClient } from "./client";

import type {
  PaymentVerifyResponse,
} from "@/lib/types/checkout";

export async function verifyPayment(
  localOrderId: string,
  razorpayPaymentId: string,
  razorpaySignature: string
): Promise<PaymentVerifyResponse> {
  const response =
    await apiClient.post<PaymentVerifyResponse>(
      "/payments/verify",
      {
        local_order_id:
          localOrderId,

        razorpay_payment_id:
          razorpayPaymentId,

        razorpay_signature:
          razorpaySignature,
      }
    );

  return response.data;
}