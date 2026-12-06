from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.audit_event import (
    AuditActorType,
    AuditEventType,
)
from app.schemas.cart import (
    CartItemAdd,
    CartItemReplace,
    CartRead,
)
from app.services.audit_service import log_event
from app.services.cart_service import (
    CartItemNotFoundError,
    CartNotFoundError,
    ProductAlreadyInCartError,
    ProductNotFoundError,
    ProductUnavailableError,
    SessionNotFoundError,
    add_product,
    build_cart_response,
    create_cart,
    get_cart_by_id,
    get_cart_by_session,
    get_session,
    remove_product,
    replace_product,
)
from app.services.policy_service import (
    PolicyViolationError,
)

router = APIRouter(
    tags=["Carts"],
)


def _error(
    status_code: int,
    code: str,
    message: str,
) -> HTTPException:
    return HTTPException(
        status_code=status_code,
        detail={
            "code": code,
            "message": message,
        },
    )


def _handle_cart_error(error: Exception) -> None:
    if isinstance(error, PolicyViolationError):
        first_violation = (
            error.result.violations[0]
            if error.result.violations
            else None
        )

        if first_violation is None:
            raise _error(
                status.HTTP_409_CONFLICT,
                "POLICY_VIOLATION",
                "Commerce policy blocked this action.",
            )

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": first_violation.code.value,
                "message": first_violation.message,
                "details": first_violation.details,
            },
        )

    if isinstance(error, SessionNotFoundError):
        raise _error(
            status.HTTP_404_NOT_FOUND,
            "SESSION_NOT_FOUND",
            "Shopping session not found.",
        )

    if isinstance(error, CartNotFoundError):
        raise _error(
            status.HTTP_404_NOT_FOUND,
            "CART_NOT_FOUND",
            "Cart not found.",
        )

    if isinstance(error, ProductNotFoundError):
        raise _error(
            status.HTTP_404_NOT_FOUND,
            "PRODUCT_NOT_FOUND",
            "Product not found.",
        )

    if isinstance(error, ProductUnavailableError):
        raise _error(
            status.HTTP_409_CONFLICT,
            "PRODUCT_UNAVAILABLE",
            "Product is unavailable or requested quantity exceeds stock.",
        )

    if isinstance(error, ProductAlreadyInCartError):
        raise _error(
            status.HTTP_409_CONFLICT,
            "PRODUCT_ALREADY_IN_CART",
            "Product already exists in this cart.",
        )

    if isinstance(error, CartItemNotFoundError):
        raise _error(
            status.HTTP_404_NOT_FOUND,
            "CART_ITEM_NOT_FOUND",
            "Product is not present in the cart.",
        )

    raise error


@router.post(
    "/sessions/{session_id}/cart",
    response_model=CartRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create or get cart for a shopping session",
)
def create_session_cart(
    session_id: UUID,
    db: Session = Depends(get_db),
) -> CartRead:
    try:
        cart = create_cart(
            db=db,
            session_id=session_id,
        )
    except Exception as error:
        _handle_cart_error(error)
        raise

    shopping_session = get_session(
        db,
        session_id,
    )

    return build_cart_response(
        cart,
        shopping_session,
    )


@router.get(
    "/sessions/{session_id}/cart",
    response_model=CartRead,
    summary="Get cart for a shopping session",
)
def get_session_cart(
    session_id: UUID,
    db: Session = Depends(get_db),
) -> CartRead:
    shopping_session = get_session(
        db,
        session_id,
    )

    if shopping_session is None:
        raise _error(
            status.HTTP_404_NOT_FOUND,
            "SESSION_NOT_FOUND",
            "Shopping session not found.",
        )

    cart = get_cart_by_session(
        db,
        session_id,
    )

    if cart is None:
        raise _error(
            status.HTTP_404_NOT_FOUND,
            "CART_NOT_FOUND",
            "Cart not found.",
        )

    return build_cart_response(
        cart,
        shopping_session,
    )


@router.post(
    "/carts/{cart_id}/items",
    response_model=CartRead,
    summary="Add product to cart",
)
def add_cart_item(
    cart_id: UUID,
    payload: CartItemAdd,
    db: Session = Depends(get_db),
) -> CartRead:
    previous_total_paise = None
    if payload.source == "cross_sell":
        existing_cart = get_cart_by_id(db, cart_id)
        previous_total_paise = (
            existing_cart.total_paise
            if existing_cart is not None
            else None
        )

    try:
        cart = add_product(
            db=db,
            cart_id=cart_id,
            product_id=payload.product_id,
            quantity=payload.quantity,
        )
    except Exception as error:
        _handle_cart_error(error)
        raise

    shopping_session = get_session(
        db,
        cart.session_id,
    )

    if payload.source == "cross_sell":
        log_event(
            db,
            session_id=cart.session_id,
            event_type=AuditEventType.CROSS_SELL_ACCEPTED,
            actor_type=AuditActorType.USER,
            message="Customer added an optional product to the look.",
            metadata={
                "cart_id": str(cart.id),
                "product_id": str(payload.product_id),
                "cart_version": cart.version,
                "old_total_paise": previous_total_paise,
                "new_total_paise": cart.total_paise,
                "added_value_paise": (
                    cart.total_paise - previous_total_paise
                    if previous_total_paise is not None
                    else None
                ),
                "remaining_budget_paise": (
                    shopping_session.budget_paise - cart.total_paise
                ),
            },
            commit=True,
        )

    return build_cart_response(
        cart,
        shopping_session,
    )


@router.delete(
    "/carts/{cart_id}/items/{product_id}",
    response_model=CartRead,
    summary="Remove product from cart",
)
def delete_cart_item(
    cart_id: UUID,
    product_id: UUID,
    db: Session = Depends(get_db),
) -> CartRead:
    try:
        cart = remove_product(
            db=db,
            cart_id=cart_id,
            product_id=product_id,
        )
    except Exception as error:
        _handle_cart_error(error)
        raise

    shopping_session = get_session(
        db,
        cart.session_id,
    )

    return build_cart_response(
        cart,
        shopping_session,
    )


@router.post(
    "/carts/{cart_id}/replace",
    response_model=CartRead,
    summary="Replace a product in the cart",
)
def replace_cart_item(
    cart_id: UUID,
    payload: CartItemReplace,
    db: Session = Depends(get_db),
) -> CartRead:
    try:
        cart = replace_product(
            db=db,
            cart_id=cart_id,
            old_product_id=payload.old_product_id,
            new_product_id=payload.new_product_id,
            quantity=payload.quantity,
        )
    except Exception as error:
        _handle_cart_error(error)
        raise

    shopping_session = get_session(
        db,
        cart.session_id,
    )

    return build_cart_response(
        cart,
        shopping_session,
    )