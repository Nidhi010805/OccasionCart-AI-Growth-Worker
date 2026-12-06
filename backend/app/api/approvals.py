from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.approval import ApprovalRead
from app.services.approval_service import (
    CartNotFoundForApprovalError,
    EmptyCartApprovalError,
    SessionNotFoundForApprovalError,
    approve_cart,
    get_latest_approval,
)
from app.services.policy_service import PolicyViolationError


router = APIRouter(
    prefix="/carts",
    tags=["Approvals"],
)


@router.post(
    "/{cart_id}/approve",
    response_model=ApprovalRead,
    status_code=status.HTTP_201_CREATED,
    summary="Approve the exact current cart",
)
def approve_current_cart(
    cart_id: UUID,
    db: Session = Depends(get_db),
) -> ApprovalRead:
    """Approve the latest server-side cart state for this cart id.

    The endpoint intentionally accepts no cart version from the client. The
    approval service loads the current cart and records its exact version.
    """
    try:
        approval = approve_cart(
            db=db,
            cart_id=cart_id,
        )
        return approval

    except CartNotFoundForApprovalError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "CART_NOT_FOUND",
                "message": "Cart not found.",
            },
        )

    except SessionNotFoundForApprovalError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "SESSION_NOT_FOUND",
                "message": "Shopping session not found.",
            },
        )

    except EmptyCartApprovalError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "EMPTY_CART",
                "message": "An empty cart cannot be approved.",
            },
        )

    except PolicyViolationError as error:
        violation = error.result.violations[0]

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": violation.code.value,
                "message": violation.message,
                "details": violation.details,
            },
        )


@router.get(
    "/{cart_id}/approval",
    response_model=ApprovalRead,
    summary="Get latest approval for a cart",
)
def get_cart_approval(
    cart_id: UUID,
    db: Session = Depends(get_db),
) -> ApprovalRead:
    approval = get_latest_approval(
        db=db,
        cart_id=cart_id,
    )

    if approval is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "APPROVAL_NOT_FOUND",
                "message": "No approval exists for this cart.",
            },
        )

    return approval
