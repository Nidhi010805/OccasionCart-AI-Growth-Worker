export interface Approval {
  id: string;
  session_id: string;
  cart_id: string;
  cart_version: number;
  approved_amount_paise: number;
  status: "ACTIVE" | "INVALIDATED" | "USED";
  created_at: string;
  invalidated_at?: string | null;
  used_at?: string | null;
}

export interface CheckoutViolation {
  code: string;
  message: string;
  details: Record<string, unknown>;
}

export interface CheckoutValidation {
  valid: boolean;
  cart_id: string | null;
  cart_version: number | null;
  amount_paise: number | null;
  violations: CheckoutViolation[];
}

export interface RazorpayOrder {
  local_order_id: string;

  cart_id: string;
  cart_version: number;

  razorpay_order_id: string;
  key_id: string;

  amount_paise: number;
  currency: string;

  status: string;
}

export interface PaymentVerifyResponse {
  success: boolean;

  local_order_id: string;

  razorpay_order_id: string;
  razorpay_payment_id: string;

  amount_paise: number;
  currency: string;

  order_status: string;
}

export interface RecoveryIssue {
  code: string;
  affected_product_id: string;
  message: string;
  current_cart_version: number;

  old_price_paise?: number | null;
  current_price_paise?: number | null;

  requested_quantity?: number | null;
  available_quantity?: number | null;
}

export interface RecoveryCandidate {
  product_id: string;
  sku: string;
  name: string;
  category: string;

  price_paise: number;

  primary_color?: string | null;
  image_url?: string | null;

  price_difference_paise: number;

  projected_cart_total_paise: number;
  projected_remaining_paise: number;

  within_budget: boolean;
}

export interface RecoveryPlan {
  cart_id: string;
  session_id: string;

  recovery_required: boolean;

  issues: RecoveryIssue[];
  candidates: RecoveryCandidate[];
}

export interface RecoveryApplyResponse {
  cart_id: string;
  cart_version: number;

  old_product_id: string;
  replacement_product_id: string;

  total_paise: number;
  budget_paise: number;
  remaining_paise: number;

  approval_required: boolean;
}