import { apiClient } from "./client";

import type {
  MerchantManifest,
} from "@/lib/types/commerce";


export async function getCommerceManifest(): Promise<MerchantManifest> {
  const response =
    await apiClient.get<MerchantManifest>(
      "/commerce/manifest"
    );

  return response.data;
}