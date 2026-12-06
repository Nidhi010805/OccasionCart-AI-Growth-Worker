from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AnalyticsOverviewRead(BaseModel):
    total_sessions: int
    total_carts: int
    total_orders: int
    paid_orders: int

    total_revenue_paise: int
    average_order_value_paise: int

    checkout_conversion_rate: float

    checkout_blocked_count: int
    recovery_required_count: int
    payment_failed_count: int


class BusinessImpactRead(BaseModel):
    approved_cart_value_paise: int
    average_approved_cart_value_paise: int
    approved_cart_count: int

    cross_sell_offered_count: int
    cross_sell_accepted_count: int
    cross_sell_added_value_paise: int
    cross_sell_acceptance_rate: float

    successful_recoveries: int
    recovered_cart_value_paise: int

    approval_invalidated_count: int


class RecentOrderRead(BaseModel):
    order_id: UUID
    session_id: UUID
    cart_id: UUID

    amount_paise: int
    currency: str
    status: str

    razorpay_order_id: str
    razorpay_payment_id: str | None

    created_at: datetime
    paid_at: datetime | None


class RecentSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    session_id: UUID
    occasion: str | None
    budget_paise: int
    status: str
    created_at: datetime


class CategoryPerformanceRead(BaseModel):
    category: str
    quantity: int
    revenue_paise: int


class TopOccasionRead(BaseModel):
    occasion: str
    sessions: int


class MerchantAnalyticsRead(BaseModel):
    overview: AnalyticsOverviewRead
    business_impact: BusinessImpactRead

    recent_orders: list[RecentOrderRead]
    recent_sessions: list[RecentSessionRead]

    category_performance: list[CategoryPerformanceRead]
    top_occasions: list[TopOccasionRead]