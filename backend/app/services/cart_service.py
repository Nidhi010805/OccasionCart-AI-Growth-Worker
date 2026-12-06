from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import (
    Session,
    selectinload,
)

from app.models.cart import (
    Cart,
    CartItem,
)
from app.models.product import Product
from app.models.shopping_session import (
    ShoppingSession,
)
from app.services.policy_service import (
    enforce_policy,
    validate_cart_mutation,
)
from app.services.approval_service import (
    invalidate_active_approval,
)
from app.models.audit_event import (
    AuditActorType,
    AuditEventType,
)
from app.services.audit_service import log_event


class CartError(Exception):
    """Base exception for cart business errors."""


class CartNotFoundError(CartError):
    pass


class SessionNotFoundError(CartError):
    pass


class ProductNotFoundError(CartError):
    pass


class ProductUnavailableError(CartError):
    pass


class ProductAlreadyInCartError(CartError):
    pass


class CartItemNotFoundError(CartError):
    pass


def get_session(
    db: Session,
    session_id: UUID,
) -> ShoppingSession | None:
    return db.scalar(
        select(
            ShoppingSession
        ).where(
            ShoppingSession.id
            == session_id
        )
    )


def get_product(
    db: Session,
    product_id: UUID,
) -> Product | None:
    return db.scalar(
        select(
            Product
        ).where(
            Product.id == product_id
        )
    )


def get_cart_by_id(
    db: Session,
    cart_id: UUID,
) -> Cart | None:
    statement = (
        select(Cart)
        .options(
            selectinload(
                Cart.items
            ).selectinload(
                CartItem.product
            )
        )
        .where(
            Cart.id == cart_id
        )
    )

    return db.scalar(statement)


def get_cart_by_session(
    db: Session,
    session_id: UUID,
) -> Cart | None:
    statement = (
        select(Cart)
        .options(
            selectinload(
                Cart.items
            ).selectinload(
                CartItem.product
            )
        )
        .where(
            Cart.session_id
            == session_id
        )
    )

    return db.scalar(statement)


def calculate_cart_total(
    cart: Cart,
) -> int:
    return sum(
        item.unit_price_paise
        * item.quantity
        for item in cart.items
    )


def recalculate_cart(
    db: Session,
    cart: Cart,
    increment_version: bool = True,
    commit: bool = True,
) -> Cart:
    cart.total_paise = (
        calculate_cart_total(
            cart
        )
    )

    if increment_version:
        cart.version += 1

        # A new cart version is a materially
        # different transaction.
        # Any previous approval must no longer
        # authorize it.
        invalidate_active_approval(
            db,
            cart.id,
            commit=False,
        )

    db.add(cart)

    if commit:
        db.commit()
    else:
        db.flush()

    return get_cart_by_id(
        db,
        cart.id,
    )  # type: ignore[return-value]


def create_cart(
    db: Session,
    session_id: UUID,
) -> Cart:
    shopping_session = get_session(
        db,
        session_id,
    )

    if shopping_session is None:
        raise SessionNotFoundError

    existing = get_cart_by_session(
        db,
        session_id,
    )

    if existing is not None:
        return existing

    cart = Cart(
        session_id=session_id,
        version=1,
        total_paise=0,
    )

    db.add(cart)
    db.flush()

    log_event(
        db,
        session_id=session_id,
        event_type=AuditEventType.CART_CREATED,
        actor_type=AuditActorType.SYSTEM,
        message="Shopping cart created.",
        metadata={
            "cart_id": str(
                cart.id
            ),
            "cart_version": (
                cart.version
            ),
        },
        commit=False,
    )

    db.commit()
    db.refresh(cart)

    return get_cart_by_id(
        db,
        cart.id,
    )


def add_product(
    db: Session,
    cart_id: UUID,
    product_id: UUID,
    quantity: int,
    *,
    actor_type: AuditActorType = AuditActorType.USER,
) -> Cart:
    cart = get_cart_by_id(
        db,
        cart_id,
    )

    if cart is None:
        raise CartNotFoundError

    product = get_product(
        db,
        product_id,
    )

    if product is None:
        raise ProductNotFoundError

    existing_item = next(
        (
            item
            for item in cart.items
            if item.product_id
            == product_id
        ),
        None,
    )

    if existing_item is not None:
        raise ProductAlreadyInCartError

    proposed_total = (
        cart.total_paise
        + (
            product.price_paise
            * quantity
        )
    )

    shopping_session = get_session(
        db,
        cart.session_id,
    )

    if shopping_session is None:
        raise SessionNotFoundError

    policy_result = validate_cart_mutation(
        product=product,
        quantity=quantity,
        budget_paise=(
            shopping_session.budget_paise
        ),
        proposed_total_paise=(
            proposed_total
        ),
    )

    if not policy_result.valid:
        log_event(
            db,
            session_id=cart.session_id,
            event_type=(
                AuditEventType
                .POLICY_VALIDATION_FAILED
            ),
            actor_type=(
                AuditActorType.SYSTEM
            ),
            message=(
                "Product add blocked "
                "by commerce policy."
            ),
            metadata={
                "cart_id": str(
                    cart.id
                ),
                "product_id": str(
                    product.id
                ),
                "violations": [
                    {
                        "code": (
                            violation
                            .code
                            .value
                        ),
                        "message": (
                            violation
                            .message
                        ),
                        "details": (
                            violation
                            .details
                        ),
                    }
                    for violation
                    in policy_result.violations
                ],
            },
            commit=True,
        )

    enforce_policy(
        policy_result
    )

    item = CartItem(
        cart_id=cart.id,
        product_id=product.id,
        quantity=quantity,
        unit_price_paise=(
            product.price_paise
        ),
    )

    db.add(item)
    db.flush()

    cart.items.append(
        item
    )

    updated_cart = recalculate_cart(
        db=db,
        cart=cart,
        increment_version=True,
    )

    log_event(
        db,
        session_id=(
            updated_cart.session_id
        ),
        event_type=(
            AuditEventType.PRODUCT_ADDED
        ),
        actor_type=actor_type,
        message="Product added to cart.",
        metadata={
            "cart_id": str(
                updated_cart.id
            ),
            "product_id": str(
                product.id
            ),
            "sku": product.sku,
            "quantity": quantity,
            "unit_price_paise": (
                product.price_paise
            ),
            "cart_total_paise": (
                updated_cart.total_paise
            ),
            "cart_version": (
                updated_cart.version
            ),
        },
        commit=True,
    )

    return get_cart_by_id(
        db,
        updated_cart.id,
    )


def remove_product(
    db: Session,
    cart_id: UUID,
    product_id: UUID,
) -> Cart:
    cart = get_cart_by_id(
        db,
        cart_id,
    )

    if cart is None:
        raise CartNotFoundError

    item = next(
        (
            cart_item
            for cart_item in cart.items
            if cart_item.product_id
            == product_id
        ),
        None,
    )

    if item is None:
        raise CartItemNotFoundError

    removed_quantity = (
        item.quantity
    )

    removed_price = (
        item.unit_price_paise
    )

    cart.items.remove(
        item
    )

    updated_cart = recalculate_cart(
        db=db,
        cart=cart,
        increment_version=True,
        commit=False,
    )

    log_event(
        db,
        session_id=(
            updated_cart.session_id
        ),
        event_type=(
            AuditEventType.PRODUCT_REMOVED
        ),
        actor_type=(
            AuditActorType.USER
        ),
        message="Product removed from cart.",
        metadata={
            "cart_id": str(
                updated_cart.id
            ),
            "product_id": str(
                product_id
            ),
            "quantity": (
                removed_quantity
            ),
            "unit_price_paise": (
                removed_price
            ),
            "cart_total_paise": (
                updated_cart.total_paise
            ),
            "cart_version": (
                updated_cart.version
            ),
        },
        commit=False,
    )

    db.commit()

    return get_cart_by_id(
        db,
        updated_cart.id,
    )


def replace_product(
    db: Session,
    cart_id: UUID,
    old_product_id: UUID,
    new_product_id: UUID,
    quantity: int,
) -> Cart:
    cart = get_cart_by_id(
        db,
        cart_id,
    )

    if cart is None:
        raise CartNotFoundError

    old_item = next(
        (
            item
            for item in cart.items
            if item.product_id
            == old_product_id
        ),
        None,
    )

    if old_item is None:
        raise CartItemNotFoundError

    new_product = get_product(
        db,
        new_product_id,
    )

    if new_product is None:
        raise ProductNotFoundError

    duplicate = next(
        (
            item
            for item in cart.items
            if (
                item.product_id
                == new_product_id
                and item.id
                != old_item.id
            )
        ),
        None,
    )

    if duplicate is not None:
        raise ProductAlreadyInCartError

    old_line_total = (
        old_item.unit_price_paise
        * old_item.quantity
    )

    new_line_total = (
        new_product.price_paise
        * quantity
    )

    proposed_total = (
        cart.total_paise
        - old_line_total
        + new_line_total
    )

    shopping_session = get_session(
        db,
        cart.session_id,
    )

    if shopping_session is None:
        raise SessionNotFoundError

    policy_result = validate_cart_mutation(
        product=new_product,
        quantity=quantity,
        budget_paise=(
            shopping_session.budget_paise
        ),
        proposed_total_paise=(
            proposed_total
        ),
    )

    if not policy_result.valid:
        log_event(
            db,
            session_id=(
                cart.session_id
            ),
            event_type=(
                AuditEventType
                .POLICY_VALIDATION_FAILED
            ),
            actor_type=(
                AuditActorType.SYSTEM
            ),
            message=(
                "Product replacement blocked "
                "by commerce policy."
            ),
            metadata={
                "cart_id": str(
                    cart.id
                ),
                "old_product_id": str(
                    old_product_id
                ),
                "new_product_id": str(
                    new_product_id
                ),
                "violations": [
                    {
                        "code": (
                            violation
                            .code
                            .value
                        ),
                        "message": (
                            violation
                            .message
                        ),
                        "details": (
                            violation
                            .details
                        ),
                    }
                    for violation
                    in policy_result.violations
                ],
            },
            commit=True,
        )

    enforce_policy(
        policy_result
    )

    old_item.product_id = (
        new_product.id
    )
    old_item.quantity = (
        quantity
    )
    old_item.unit_price_paise = (
        new_product.price_paise
    )

    db.add(
        old_item
    )
    db.flush()

    updated_cart = recalculate_cart(
        db=db,
        cart=cart,
        increment_version=True,
    )

    log_event(
        db,
        session_id=(
            updated_cart.session_id
        ),
        event_type=(
            AuditEventType.PRODUCT_REPLACED
        ),
        actor_type=(
            AuditActorType.USER
        ),
        message=(
            "Cart product replaced."
        ),
        metadata={
            "cart_id": str(
                updated_cart.id
            ),
            "old_product_id": str(
                old_product_id
            ),
            "new_product_id": str(
                new_product_id
            ),
            "quantity": quantity,
            "new_unit_price_paise": (
                new_product.price_paise
            ),
            "cart_total_paise": (
                updated_cart.total_paise
            ),
            "cart_version": (
                updated_cart.version
            ),
        },
        commit=True,
    )

    return get_cart_by_id(
        db,
        updated_cart.id,
    )


def build_cart_response(
    cart: Cart,
    shopping_session: ShoppingSession,
) -> dict:
    items = []

    for item in cart.items:
        product = item.product

        items.append(
            {
                "id": item.id,
                "product_id": (
                    item.product_id
                ),
                "quantity": (
                    item.quantity
                ),
                "unit_price_paise": (
                    item.unit_price_paise
                ),
                "line_total_paise": (
                    item.unit_price_paise
                    * item.quantity
                ),
                "product_name": getattr(
                    product,
                    "name",
                    None,
                ),
                "product_sku": getattr(
                    product,
                    "sku",
                    None,
                ),
                "product_category": (
                    str(
                        product.category.value
                    )
                    if (
                        product is not None
                        and hasattr(
                            product.category,
                            "value",
                        )
                    )
                    else (
                        str(
                            product.category
                        )
                        if product is not None
                        else None
                    )
                ),
                "primary_color": (
                    getattr(
                        product,
                        "primary_color",
                        None,
                    )
                    if product is not None
                    else None
                ),
                "image_url": (
                    getattr(
                        product,
                        "image_url",
                        None,
                    )
                    if product is not None
                    else None
                ),
            }
        )

    remaining = (
        shopping_session.budget_paise
        - cart.total_paise
    )

    return {
        "id": cart.id,
        "session_id": (
            cart.session_id
        ),
        "version": cart.version,
        "status": cart.status,
        "total_paise": (
            cart.total_paise
        ),
        "budget_paise": (
            shopping_session.budget_paise
        ),
        "remaining_paise": (
            remaining
        ),
        "within_budget": (
            remaining >= 0
        ),
        "items": items,
        "created_at": (
            cart.created_at
        ),
        "updated_at": (
            cart.updated_at
        ),
    }