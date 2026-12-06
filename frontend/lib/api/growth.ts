import { apiClient } from "./client";

// The merchant key is held in memory only (never in localStorage or a
// NEXT_PUBLIC_ env var). In APP_ENV=development with GROWTH_API_KEY unset,
// the backend accepts requests without it.
let merchantKey: string | null = null;

export function setMerchantKey(key: string | null) {
  merchantKey = key && key.trim() ? key.trim() : null;
}

function headers() {
  return merchantKey ? { "X-Merchant-Key": merchantKey } : {};
}

export type GrowthGoal =
  | "RECOVER_ABANDONED_CARTS"
  | "INCREASE_REPEAT_PURCHASES";

export type GeneratorMode = "template" | "primary" | "secondary" | "chain";

export interface GoalInfo {
  goal: GrowthGoal;
  description: string;
  success_metric: string;
}

export interface WorkerRun {
  id: string;
  goal: GrowthGoal;
  status: string;
  llm_mode: string;
  summary: Record<string, number>;
  created_at: string;
  paused_at: string | null;
  completed_at: string | null;
}

export interface WorkerTask {
  id: string;
  run_id: string;
  status: string;
  customer_ref: string;
  customer_name: string | null;
  eligibility_code: string | null;
  reason: string | null;
  message_text: string | null;
  original_message_text: string | null;
  edited: boolean;
  generated_by: string | null;
  generation_latency_ms: number | null;
  cart_value_paise: number | null;
  attempt_count: number;
  max_attempts: number;
  next_retry_at: string | null;
  last_error: string | null;
  decided_by: string | null;
  decided_at: string | null;
  sent_at: string | null;
  outcome: string | null;
  outcome_value_paise: number | null;
  outcome_order_ref: string | null;
  created_at: string;
}

export interface WorkerEvent {
  id: string;
  run_id: string | null;
  task_id: string | null;
  event_type: string;
  level: string;
  actor: string;
  message: string | null;
  data: Record<string, unknown>;
  created_at: string;
}

export interface TaskDetail extends WorkerTask {
  eligibility: {
    eligible: boolean;
    code: string;
    checks: { rule: string; passed: boolean; detail: string }[];
    warnings: string[];
  };
  context_snapshot: {
    data_gaps?: { code: string; detail: string }[];
    contradictions?: { code: string; detail: string }[];
  };
  recommendation: Record<string, unknown>;
  price_snapshot: Record<string, number>;
  events: WorkerEvent[];
  outbound_messages: {
    id: string;
    status: string;
    attempt: number;
    body: string;
    provider_message_id: string | null;
    error: string | null;
    idempotency_key: string;
    is_simulated: boolean;
  }[];
}

export interface GrowthMetrics {
  funnel: Record<string, number>;
  skipped_by_reason: Record<string, number>;
  generated_by: Record<string, number>;
  rates: {
    approval_rate: number | null;
    edit_rate: number | null;
    conversion_rate: number | null;
  };
  outcomes: {
    measured: number;
    converted: number;
    no_conversion: number;
    opted_out: number;
    attribution_window_open: number;
    converted_value_paise: number;
  };
  definition_of_done: Record<string, boolean | number>;
  note: string;
}

const base = "/growth";

export const growthApi = {
  goals: async () =>
    (await apiClient.get<GoalInfo[]>(`${base}/goals`, { headers: headers() })).data,

  runs: async () =>
    (await apiClient.get<WorkerRun[]>(`${base}/runs`, { headers: headers() })).data,

  run: async (id: string) =>
    (
      await apiClient.get<WorkerRun & { tasks: WorkerTask[] }>(`${base}/runs/${id}`, {
        headers: headers(),
      })
    ).data,

  startRun: async (goal: GrowthGoal, generator: GeneratorMode) =>
    (
      await apiClient.post<WorkerRun>(
        `${base}/runs`,
        { goal, generator },
        { headers: headers() }
      )
    ).data,

  pause: async (id: string) =>
    (await apiClient.post<WorkerRun>(`${base}/runs/${id}/pause`, null, { headers: headers() }))
      .data,

  resume: async (id: string) =>
    (await apiClient.post<WorkerRun>(`${base}/runs/${id}/resume`, null, { headers: headers() }))
      .data,

  task: async (id: string) =>
    (await apiClient.get<TaskDetail>(`${base}/tasks/${id}`, { headers: headers() })).data,

  approve: async (id: string, editedText?: string) =>
    (
      await apiClient.post<WorkerTask>(
        `${base}/tasks/${id}/approve`,
        editedText ? { edited_text: editedText } : {},
        { headers: headers() }
      )
    ).data,

  reject: async (id: string, reason?: string) =>
    (
      await apiClient.post<WorkerTask>(
        `${base}/tasks/${id}/reject`,
        { reason: reason || null },
        { headers: headers() }
      )
    ).data,

  execute: async () =>
    (await apiClient.post<Record<string, number>>(`${base}/execute`, null, { headers: headers() }))
      .data,

  recover: async () =>
    (await apiClient.post<Record<string, unknown>>(`${base}/recover`, null, { headers: headers() }))
      .data,

  attribute: async () =>
    (
      await apiClient.post<Record<string, number>>(`${base}/outcomes/attribute`, null, {
        headers: headers(),
      })
    ).data,

  metrics: async (runId?: string) =>
    (
      await apiClient.get<GrowthMetrics>(`${base}/metrics`, {
        headers: headers(),
        params: runId ? { run_id: runId } : {},
      })
    ).data,

  events: async (runId?: string) =>
    (
      await apiClient.get<WorkerEvent[]>(`${base}/events`, {
        headers: headers(),
        params: { limit: 60, ...(runId ? { run_id: runId } : {}) },
      })
    ).data,

  // ----- development-only simulations (synthetic data) -----
  dev: {
    seed: async (reset = false) =>
      (
        await apiClient.post(`${base}/dev/seed`, null, {
          headers: headers(),
          params: { reset },
        })
      ).data,
    toolOutage: async (failureRate: number) =>
      (
        await apiClient.post(
          `${base}/dev/tool-outage`,
          { failure_rate: failureRate },
          { headers: headers() }
        )
      ).data,
    price: async (sku: string, pricePaise: number) =>
      (
        await apiClient.post(
          `${base}/dev/price`,
          { sku, price_paise: pricePaise },
          { headers: headers() }
        )
      ).data,
    stock: async (sku: string, quantity: number) =>
      (
        await apiClient.post(`${base}/dev/stock`, { sku, quantity }, { headers: headers() })
      ).data,
    purchaseCart: async (customerRef: string) =>
      (
        await apiClient.post(
          `${base}/dev/purchase-cart`,
          { customer_ref: customerRef },
          { headers: headers() }
        )
      ).data,
    optOut: async (customerRef: string) =>
      (
        await apiClient.post(
          `${base}/dev/opt-out`,
          { customer_ref: customerRef },
          { headers: headers() }
        )
      ).data,
  },
};
