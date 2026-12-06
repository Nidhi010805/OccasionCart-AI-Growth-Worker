import { apiClient } from "./client";

import type {
  MerchantAnalytics,
} from "@/lib/types/analytics";

export async function getMerchantAnalytics(
  recentLimit = 10
): Promise<MerchantAnalytics> {
  const response =
    await apiClient.get<MerchantAnalytics>(
      "/analytics/overview",
      {
        params: {
          recent_limit: recentLimit,
        },
      }
    );

  return response.data;
}