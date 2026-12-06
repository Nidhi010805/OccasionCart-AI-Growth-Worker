from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.checkout import (
    CheckoutValidationRead,
    RazorpayOrderRead,
)
from app.services.checkout_service import (
    create_payment_order,
    validate_pre_checkout,
)
from app.services.razorpay_service import (
    RazorpayConfigurationError,
    RazorpayOrderCreationError,
)
from app.schemas.checkout import (
    RecoveryApplyRead,
    RecoveryApplyRequest,
    RecoveryPlanRead,
)
from app.services.checkout_service import (
    apply_recovery_replacement,
    build_recovery_plan,
)


router = APIRouter(
    prefix="/checkout",
    tags=["Checkout"],
)


@router.post(
    "/validate/{cart_id}",
    response_model=CheckoutValidationRead,
    summary="Validate cart before checkout",
)
def validate_checkout(
    cart_id: UUID,
    db: Session = Depends(get_db),
) -> CheckoutValidationRead:
    result = validate_pre_checkout(
        db=db,
        cart_id=cart_id,
    )

    payload = {
        "valid": result.valid,
        "cart_id": result.cart_id,
        "cart_version": result.cart_version,
        "amount_paise": result.amount_paise,
        "violations": [
            {
                "code": violation.code.value,
                "message": violation.message,
                "details": violation.details,
            }
            for violation in result.violations
        ],
    }

    # Approval and all other checkout checks are evaluated server-side by
    # validate_pre_checkout. Invalid carts are normal validation outcomes.
    return CheckoutValidationRead(
        **payload,
    )


@router.post(
    "/create-order/{cart_id}",
    response_model=RazorpayOrderRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create Razorpay Test Mode order",
)
def create_checkout_order(
    cart_id: UUID,
    db: Session = Depends(get_db),
) -> RazorpayOrderRead:
    try:
        result = create_payment_order(
            db=db,
            cart_id=cart_id,
        )

    except RazorpayConfigurationError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "RAZORPAY_NOT_CONFIGURED",
                "message": "Razorpay Test Mode keys are not configured.",
            },
        )

    except RazorpayOrderCreationError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={
                "code": "RAZORPAY_ORDER_CREATION_FAILED",
                "message": "Unable to create Razorpay order.",
            },
        )

    if not result["success"]:
        validation = result["validation"]

        first = validation.violations[0]

        status_code = status.HTTP_409_CONFLICT

        if first.code.value == "CART_NOT_FOUND":
            status_code = status.HTTP_404_NOT_FOUND

        raise HTTPException(
            status_code=status_code,
            detail={
                "code": first.code.value,
                "message": first.message,
                "details": first.details,
            },
        )

    order = result["order"]

    return RazorpayOrderRead(
        local_order_id=order.id,
        cart_id=order.cart_id,
        cart_version=order.cart_version,
        razorpay_order_id=order.razorpay_order_id,
        key_id=result["key_id"],
        amount_paise=order.amount_paise,
        currency=order.currency,
        status=order.status.value,
    )
@router.get(
    "/recovery/{cart_id}",
    response_model=RecoveryPlanRead,
    summary="Get checkout recovery plan",
)
def get_checkout_recovery(
    cart_id: UUID,
    db: Session = Depends(get_db),
) -> RecoveryPlanRead:
    result = build_recovery_plan(
        db=db,
        cart_id=cart_id,
    )

    cart = result.get("cart")

    if cart is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "CART_NOT_FOUND",
                "message": "Cart not found.",
            },
        )

    return RecoveryPlanRead(
        cart_id=cart.id,
        session_id=cart.session_id,
        recovery_required=bool(
            result["issues"]
        ),
        issues=result["issues"],
        candidates=result["candidates"],
    )
@router.post(
    "/recovery/{cart_id}/apply",
    response_model=RecoveryApplyRead,
    summary="Apply a checkout recovery replacement",
)
def apply_checkout_recovery(
    cart_id: UUID,
    payload: RecoveryApplyRequest,
    db: Session = Depends(get_db),
) -> RecoveryApplyRead:
    try:
        result = apply_recovery_replacement(
            db=db,
            cart_id=cart_id,
            old_product_id=payload.old_product_id,
            replacement_product_id=(
                payload.replacement_product_id
            ),
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "RECOVERY_ITEM_NOT_FOUND",
                "message": str(exc),
            },
        )

    cart = result["cart"]
    shopping_session = result["session"]

    remaining = (
        shopping_session.budget_paise
        - cart.total_paise
    )

    return RecoveryApplyRead(
        cart_id=cart.id,
        cart_version=cart.version,
        old_product_id=payload.old_product_id,
        replacement_product_id=(
            payload.replacement_product_id
        ),
        total_paise=cart.total_paise,
        budget_paise=shopping_session.budget_paise,
        remaining_paise=remaining,
        approval_required=True,
    )
