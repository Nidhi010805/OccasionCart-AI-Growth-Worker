import { apiClient } from "./client";

import type {
  AuditTrail,
} from "@/lib/types/audit";

export async function getSessionAudit(
  sessionId: string
): Promise<AuditTrail> {
  const response =
    await apiClient.get<AuditTrail>(
      `/merchant/sessions/${sessionId}/audit`
    );

  return response.data;
}