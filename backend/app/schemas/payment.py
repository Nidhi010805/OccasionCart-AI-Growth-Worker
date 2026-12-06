from uuid import UUID

from pydantic import BaseModel, Field


class PaymentVerifyRequest(BaseModel):
    local_order_id: UUID

    razorpay_payment_id: str = Field(
        ...,
        min_length=1,
    )

    razorpay_signature: str = Field(
        ...,
        min_length=1,
    )


class PaymentVerifyResponse(BaseModel):
    success: bool

    local_order_id: UUID

    razorpay_order_id: str
    razorpay_payment_id: str

    amount_paise: int
    currency: str

    order_status: str