export interface AnalyticsOverview {
  total_sessions: number;
  total_carts: number;
  total_orders: number;
  paid_orders: number;

  total_revenue_paise: number;
  average_order_value_paise: number;

  checkout_conversion_rate: number;

  checkout_blocked_count: number;
  recovery_required_count: number;
  payment_failed_count: number;
}

export interface BusinessImpact {
  approved_cart_value_paise: number;
  average_approved_cart_value_paise: number;
  approved_cart_count: number;

  cross_sell_offered_count: number;
  cross_sell_accepted_count: number;
  cross_sell_added_value_paise: number;
  cross_sell_acceptance_rate: number;

  successful_recoveries: number;
  recovered_cart_value_paise: number;

  approval_invalidated_count: number;
}

export interface RecentOrder {
  order_id: string;
  session_id: string;
  cart_id: string;

  amount_paise: number;
  currency: string;
  status: string;

  razorpay_order_id: string;
  razorpay_payment_id?: string | null;

  created_at: string;
  paid_at?: string | null;
}

export interface RecentSession {
  session_id: string;

  occasion?: string | null;
  budget_paise: number;

  status: string;
  created_at: string;
}

export interface CategoryPerformance {
  category: string;
  quantity: number;
  revenue_paise: number;
}

export interface TopOccasion {
  occasion: string;
  sessions: number;
}

export interface MerchantAnalytics {
  overview: AnalyticsOverview;

  business_impact: BusinessImpact;

  recent_orders: RecentOrder[];
  recent_sessions: RecentSession[];

  category_performance: CategoryPerformance[];
  top_occasions: TopOccasion[];
}