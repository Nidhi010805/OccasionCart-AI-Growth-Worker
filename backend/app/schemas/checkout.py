from uuid import UUID

from pydantic import BaseModel


class CheckoutViolationRead(BaseModel):
    code: str
    message: str
    details: dict


class CheckoutValidationRead(BaseModel):
    valid: bool
    cart_id: UUID | None
    cart_version: int | None
    amount_paise: int | None
    violations: list[CheckoutViolationRead]


class RazorpayOrderRead(BaseModel):
    local_order_id: UUID
    cart_id: UUID
    cart_version: int
    razorpay_order_id: str
    key_id: str
    amount_paise: int
    currency: str
    status: str


class RecoveryCandidateRead(BaseModel):
    product_id: UUID
    sku: str
    name: str
    category: str
    price_paise: int
    primary_color: str | None
    image_url: str | None

    price_difference_paise: int
    projected_cart_total_paise: int
    projected_remaining_paise: int
    within_budget: bool


class RecoveryIssueRead(BaseModel):
    code: str
    affected_product_id: UUID
    message: str
    current_cart_version: int

    old_price_paise: int | None = None
    current_price_paise: int | None = None

    requested_quantity: int | None = None
    available_quantity: int | None = None


class RecoveryPlanRead(BaseModel):
    cart_id: UUID
    session_id: UUID
    recovery_required: bool

    issues: list[RecoveryIssueRead]
    candidates: list[RecoveryCandidateRead]


class RecoveryApplyRequest(BaseModel):
    old_product_id: UUID
    replacement_product_id: UUID


class RecoveryApplyRead(BaseModel):
    cart_id: UUID
    cart_version: int

    old_product_id: UUID
    replacement_product_id: UUID

    total_paise: int
    budget_paise: int
    remaining_paise: int

    approval_required: bool