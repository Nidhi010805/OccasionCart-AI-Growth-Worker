from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.payment import (
    PaymentVerifyRequest,
    PaymentVerifyResponse,
)
from app.services.payment_service import (
    PaymentAlreadyProcessedError,
    PaymentOrderNotFoundError,
    PaymentVerificationFailedError,
    verify_and_complete_payment,
)


router = APIRouter(
    prefix="/payments",
    tags=["Payments"],
)


@router.post(
    "/verify",
    response_model=PaymentVerifyResponse,
    summary="Verify Razorpay payment signature",
)
def verify_payment(
    payload: PaymentVerifyRequest,
    db: Session = Depends(get_db),
) -> PaymentVerifyResponse:
    try:
        order = verify_and_complete_payment(
            db=db,
            local_order_id=payload.local_order_id,
            razorpay_payment_id=payload.razorpay_payment_id,
            razorpay_signature=payload.razorpay_signature,
        )

    except PaymentOrderNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "ORDER_NOT_FOUND",
                "message": "Local payment order not found.",
            },
        )

    except PaymentAlreadyProcessedError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "ORDER_ALREADY_PROCESSED",
                "message": "This order was already processed with another payment.",
            },
        )

    except PaymentVerificationFailedError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "PAYMENT_SIGNATURE_INVALID",
                "message": "Razorpay payment signature verification failed.",
            },
        )

    return PaymentVerifyResponse(
        success=True,
        local_order_id=order.id,
        razorpay_order_id=order.razorpay_order_id,
        razorpay_payment_id=order.razorpay_payment_id,
        amount_paise=order.amount_paise,
        currency=order.currency,
        order_status=order.status.value,
    )