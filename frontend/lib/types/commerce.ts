export interface CommerceCapability {
  name: string;
  method: string;
  path: string;
  money_action: boolean;
  requires_authorization: boolean;
}

export interface MerchantManifest {
  merchant: string;
  protocol_version: string;
  mode: "test";
  currency: "INR";
  settlement_provider: string;
  agent_readable_catalog: boolean;
  capabilities: CommerceCapability[];
  guardrails: string[];
  auditability: string[];
}