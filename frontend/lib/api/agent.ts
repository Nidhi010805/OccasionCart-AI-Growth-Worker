import { apiClient } from "./client";

import type {
  AgentRefineResponse,
  AgentRunResponse,
} from "@/lib/types/agent";

export async function runAgent(
  prompt: string,
  createCart = true
): Promise<AgentRunResponse> {
  const response =
    await apiClient.post<AgentRunResponse>(
      "/agent/run",
      {
        prompt,
        create_cart: createCart,
      }
    );

  return response.data;
}

export async function refineCart(
  sessionId: string,
  message: string
): Promise<AgentRefineResponse> {
  const response =
    await apiClient.post<AgentRefineResponse>(
      "/agent/refine-cart",
      {
        session_id: sessionId,
        message,
      }
    );

  return response.data;
}