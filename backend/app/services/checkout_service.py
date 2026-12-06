from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.approval import ApprovalStatus
from app.models.cart import Cart, CartItem, CartStatus
from app.models.product import Product
from app.models.shopping_session import ShoppingSession
from app.models.audit_event import AuditActorType, AuditEventType
from app.services.approval_service import get_latest_approval
from app.services.audit_service import log_event
from app.models.order import Order, OrderStatus
from app.services.razorpay_service import (
    create_razorpay_order,
    get_public_key_id,
)
from app.services.cart_service import (
    get_cart_by_id,
    replace_product,
)
from app.services.product_service import (
    find_recovery_candidates,
)


class CheckoutViolationCode(str, Enum):
    CART_NOT_FOUND = "CART_NOT_FOUND"
    CART_CANCELLED = "CART_CANCELLED"
    CART_ALREADY_COMPLETED = "CART_ALREADY_COMPLETED"
    CART_CHANGED_BEFORE_PAYMENT = "CART_CHANGED_BEFORE_PAYMENT"
    EMPTY_CART = "EMPTY_CART"
    SESSION_NOT_FOUND = "SESSION_NOT_FOUND"
    PRODUCT_NOT_FOUND = "PRODUCT_NOT_FOUND"
    PRODUCT_INACTIVE = "PRODUCT_INACTIVE"
    PRODUCT_OUT_OF_STOCK = "PRODUCT_OUT_OF_STOCK"
    PRICE_CHANGED = "PRICE_CHANGED"
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
    APPROVAL_REQUIRED = "APPROVAL_REQUIRED"
    APPROVAL_VERSION_MISMATCH = "APPROVAL_VERSION_MISMATCH"
    APPROVAL_AMOUNT_MISMATCH = "APPROVAL_AMOUNT_MISMATCH"


@dataclass
class CheckoutViolation:
    code: CheckoutViolationCode
    message: str
    details: dict = field(default_factory=dict)


@dataclass
class CheckoutValidationResult:
    valid: bool
    cart_id: UUID | None = None
    cart_version: int | None = None
    amount_paise: int | None = None
    violations: list[CheckoutViolation] = field(default_factory=list)


def _get_cart(
    db: Session,
    cart_id: UUID,
) -> Cart | None:
    statement = (
        select(Cart)
        .options(
            selectinload(Cart.items)
        )
        .where(Cart.id == cart_id)
    )

    return db.scalar(statement)


def _get_session(
    db: Session,
    session_id: UUID,
) -> ShoppingSession | None:
    return db.scalar(
        select(ShoppingSession).where(
            ShoppingSession.id == session_id
        )
    )


def _get_product(
    db: Session,
    product_id: UUID,
) -> Product | None:
    return db.scalar(
        select(Product).where(
            Product.id == product_id
        )
    )


def validate_pre_checkout(
    db: Session,
    cart_id: UUID,
) -> CheckoutValidationResult:
    violations: list[CheckoutViolation] = []

    cart = _get_cart(
        db,
        cart_id,
    )

    if cart is None:
        return CheckoutValidationResult(
            valid=False,
            cart_id=cart_id,
            violations=[
                CheckoutViolation(
                    code=CheckoutViolationCode.CART_NOT_FOUND,
                    message="Cart not found.",
                )
            ],
        )

    if cart.status == CartStatus.CANCELLED:
        violations.append(
            CheckoutViolation(
                code=CheckoutViolationCode.CART_CANCELLED,
                message=(
                    "This cart has been cancelled and cannot be checked out."
                ),
            )
        )

    elif cart.status == CartStatus.COMPLETED:
        violations.append(
            CheckoutViolation(
                code=CheckoutViolationCode.CART_ALREADY_COMPLETED,
                message="This cart has already been completed.",
            )
        )

    shopping_session = _get_session(
        db,
        cart.session_id,
    )

    if shopping_session is None:
        violations.append(
            CheckoutViolation(
                code=CheckoutViolationCode.SESSION_NOT_FOUND,
                message="Shopping session not found.",
            )
        )

    if not cart.items:
        violations.append(
            CheckoutViolation(
                code=CheckoutViolationCode.EMPTY_CART,
                message="Cannot checkout an empty cart.",
            )
        )

    for item in cart.items:
        product = _get_product(
            db,
            item.product_id,
        )

        if product is None:
            violations.append(
                CheckoutViolation(
                    code=CheckoutViolationCode.PRODUCT_NOT_FOUND,
                    message="A cart product no longer exists.",
                    details={
                        "product_id": str(item.product_id),
                    },
                )
            )
            continue

        if not product.is_active:
            violations.append(
                CheckoutViolation(
                    code=CheckoutViolationCode.PRODUCT_INACTIVE,
                    message="A cart product is no longer active.",
                    details={
                        "product_id": str(product.id),
                        "sku": product.sku,
                    },
                )
            )

        if product.stock_quantity < item.quantity:
            violations.append(
                CheckoutViolation(
                    code=CheckoutViolationCode.PRODUCT_OUT_OF_STOCK,
                    message="A cart product no longer has sufficient stock.",
                    details={
                        "product_id": str(product.id),
                        "requested_quantity": item.quantity,
                        "available_quantity": product.stock_quantity,
                    },
                )
            )

        if product.price_paise != item.unit_price_paise:
            violations.append(
                CheckoutViolation(
                    code=CheckoutViolationCode.PRICE_CHANGED,
                    message="A product price changed after it was added to the cart.",
                    details={
                        "product_id": str(product.id),
                        "old_price_paise": item.unit_price_paise,
                        "current_price_paise": product.price_paise,
                    },
                )
            )

    if (
        shopping_session is not None
        and cart.total_paise > shopping_session.budget_paise
    ):
        violations.append(
            CheckoutViolation(
                code=CheckoutViolationCode.BUDGET_EXCEEDED,
                message="Cart exceeds the shopping session budget.",
                details={
                    "budget_paise": shopping_session.budget_paise,
                    "cart_total_paise": cart.total_paise,
                    "exceeded_by_paise": (
                        cart.total_paise
                        - shopping_session.budget_paise
                    ),
                },
            )
        )

    approval = get_latest_approval(
        db,
        cart.id,
    )

    if approval is None:
        violations.append(
            CheckoutViolation(
                code=CheckoutViolationCode.APPROVAL_REQUIRED,
                message="The current cart must be approved before checkout.",
            )
        )

    else:
        if approval.cart_version != cart.version:
            violations.append(
                CheckoutViolation(
                    code=(
                        CheckoutViolationCode
                        .APPROVAL_VERSION_MISMATCH
                    ),
                    message=(
                        "Your cart changed after the previous approval. "
                        "Please review and approve the updated cart."
                    ),
                    details={
                        "approved_version": approval.cart_version,
                        "current_version": cart.version,
                    },
                )
            )

        elif approval.status != ApprovalStatus.ACTIVE:
            violations.append(
                CheckoutViolation(
                    code=CheckoutViolationCode.APPROVAL_REQUIRED,
                    message=(
                        "The current cart does not have an active approval. "
                        "Please review and approve the cart before checkout."
                    ),
                )
            )

        if approval.approved_amount_paise != cart.total_paise:
            violations.append(
                CheckoutViolation(
                    code=CheckoutViolationCode.APPROVAL_AMOUNT_MISMATCH,
                    message="The approved amount does not match the current cart total.",
                    details={
                        "approved_amount_paise": approval.approved_amount_paise,
                        "current_total_paise": cart.total_paise,
                    },
                )
            )

    result = CheckoutValidationResult(
        valid=not violations,
        cart_id=cart.id,
        cart_version=cart.version,
        amount_paise=cart.total_paise,
        violations=violations,
    )

    if result.valid:
        log_event(
            db,
            session_id=cart.session_id,
            event_type=AuditEventType.CHECKOUT_VALIDATED,
            actor_type=AuditActorType.SYSTEM,
            message="Cart passed pre-checkout validation.",
            metadata={
                "cart_id": str(cart.id),
                "cart_version": cart.version,
                "amount_paise": cart.total_paise,
            },
            commit=True,
        )

    else:
        log_event(
            db,
            session_id=cart.session_id,
            event_type=AuditEventType.CHECKOUT_BLOCKED,
            actor_type=AuditActorType.SYSTEM,
            message="Checkout blocked by pre-checkout validation.",
            metadata={
                "cart_id": str(cart.id),
                "cart_version": cart.version,
                "violations": [
                    {
                        "code": violation.code.value,
                        "message": violation.message,
                        "details": violation.details,
                    }
                    for violation in violations
                ],
            },
            commit=True,
        )

    return result

def build_recovery_plan(
    db: Session,
    cart_id: UUID,
) -> dict:
    cart = _get_cart(
        db,
        cart_id,
    )

    if cart is None:
        return {
            "cart": None,
            "session": None,
            "issues": [],
            "candidates": [],
        }

    shopping_session = _get_session(
        db,
        cart.session_id,
    )

    if shopping_session is None:
        return {
            "cart": cart,
            "session": None,
            "issues": [],
            "candidates": [],
        }

    issues: list[dict] = []
    candidates: list[dict] = []

    for item in cart.items:
        product = _get_product(
            db,
            item.product_id,
        )

        if product is None:
            continue

        issue_code = None
        issue_message = None

        if not product.is_active:
            issue_code = "PRODUCT_INACTIVE"
            issue_message = (
                "This product is no longer active."
            )

        elif product.stock_quantity < item.quantity:
            issue_code = "PRODUCT_OUT_OF_STOCK"
            issue_message = (
                "This product no longer has enough stock."
            )

        elif product.price_paise != item.unit_price_paise:
            issue_code = "PRICE_CHANGED"
            issue_message = (
                "This product price changed after cart approval."
            )

        if issue_code is None:
            continue

        issue = {
            "code": issue_code,
            "affected_product_id": product.id,
            "message": issue_message,
            "current_cart_version": cart.version,
            "old_price_paise": item.unit_price_paise,
            "current_price_paise": product.price_paise,
            "requested_quantity": item.quantity,
            "available_quantity": product.stock_quantity,
        }

        issues.append(issue)

        old_line_total = (
            item.unit_price_paise
            * item.quantity
        )

        amount_available_for_replacement = (
            shopping_session.budget_paise
            - (cart.total_paise - old_line_total)
        )

        max_unit_price_paise = (
            amount_available_for_replacement // item.quantity
            if item.quantity > 0
            else 0
        )

        replacement_products = find_recovery_candidates(
            db,
            original_product=product,
            exclude_product_id=product.id,
            max_price_paise=max(
                max_unit_price_paise,
                0,
            ),
            limit=5,
        )

        for candidate in replacement_products:
            new_line_total = (
                candidate.price_paise
                * item.quantity
            )

            projected_total = (
                cart.total_paise
                - old_line_total
                + new_line_total
            )

            candidates.append(
                {
                    "product_id": candidate.id,
                    "sku": candidate.sku,
                    "name": candidate.name,
                    "category": (
                        candidate.category.value
                        if hasattr(
                            candidate.category,
                            "value",
                        )
                        else str(candidate.category)
                    ),
                    "price_paise": candidate.price_paise,
                    "primary_color": candidate.primary_color,
                    "image_url": candidate.image_url,
                    "price_difference_paise": (
                        candidate.price_paise
                        - item.unit_price_paise
                    ),
                    "projected_cart_total_paise": projected_total,
                    "projected_remaining_paise": (
                        shopping_session.budget_paise
                        - projected_total
                    ),
                    "within_budget": (
                        projected_total
                        <= shopping_session.budget_paise
                    ),
                }
            )

    if issues:
        log_event(
            db,
            session_id=cart.session_id,
            event_type=AuditEventType.RECOVERY_REQUIRED,
            actor_type=AuditActorType.SYSTEM,
            message="Checkout requires recovery before payment.",
            metadata={
                "cart_id": str(cart.id),
                "cart_version": cart.version,
                "issues": [
                    {
                        **issue,
                        "affected_product_id": str(
                            issue["affected_product_id"]
                        ),
                    }
                    for issue in issues
                ],
            },
            commit=False,
        )

        log_event(
            db,
            session_id=cart.session_id,
            event_type=(
                AuditEventType.RECOVERY_CANDIDATES_GENERATED
            ),
            actor_type=AuditActorType.SYSTEM,
            message="Replacement candidates generated.",
            metadata={
                "cart_id": str(cart.id),
                "candidate_count": len(candidates),
            },
            commit=False,
        )

        db.commit()

    return {
        "cart": cart,
        "session": shopping_session,
        "issues": issues,
        "candidates": candidates,
    }


def create_payment_order(
    db: Session,
    cart_id: UUID,
) -> dict:
    """
    Validate the exact current cart and create a Razorpay Test Mode order.

    The client does not provide the amount.
    The backend derives the amount from the validated cart.
    """

    validation = validate_pre_checkout(
        db=db,
        cart_id=cart_id,
    )

    if not validation.valid:
        return {
            "success": False,
            "validation": validation,
        }

    validated_cart_version = validation.cart_version
    validated_amount_paise = validation.amount_paise

    # Revalidate immediately before any order reuse or Razorpay call. This
    # prevents an earlier successful validation from authorizing a changed cart.
    final_validation = validate_pre_checkout(
        db=db,
        cart_id=cart_id,
    )

    if not final_validation.valid:
        return {
            "success": False,
            "validation": final_validation,
        }

    # Hold the authoritative cart row lock through the provider call and
    # local order commit so cart mutations cannot commit between the guard
    # and payment-order creation.
    locked_cart = db.execute(
        select(Cart)
        .where(Cart.id == cart_id)
        .with_for_update()
    ).scalar_one_or_none()

    approval = (
        get_latest_approval(
            db,
            cart_id,
        )
        if locked_cart is not None
        else None
    )

    cart_changed_before_payment = (
        locked_cart is None
        or locked_cart.version != validated_cart_version
        or locked_cart.total_paise != validated_amount_paise
        or locked_cart.status in {
            CartStatus.CANCELLED,
            CartStatus.COMPLETED,
        }
        or approval is None
        or approval.status != ApprovalStatus.ACTIVE
        or approval.cart_version != locked_cart.version
        or approval.approved_amount_paise != locked_cart.total_paise
    )

    if cart_changed_before_payment:
        current_cart_version = (
            locked_cart.version
            if locked_cart is not None
            else None
        )
        conflict_validation = CheckoutValidationResult(
            valid=False,
            cart_id=cart_id,
            cart_version=current_cart_version,
            amount_paise=(
                locked_cart.total_paise
                if locked_cart is not None
                else None
            ),
            violations=[
                CheckoutViolation(
                    code=(
                        CheckoutViolationCode
                        .CART_CHANGED_BEFORE_PAYMENT
                    ),
                    message=(
                        "Your cart changed before payment could begin. "
                        "Please review and approve the latest cart."
                    ),
                    details={
                        "validated_cart_version": validated_cart_version,
                        "current_cart_version": current_cart_version,
                        "reason": "CART_CHANGED_BEFORE_PAYMENT",
                    },
                )
            ],
        )

        if locked_cart is not None:
            log_event(
                db,
                session_id=locked_cart.session_id,
                event_type=AuditEventType.CHECKOUT_BLOCKED,
                actor_type=AuditActorType.SYSTEM,
                message="Payment order blocked because cart changed after validation.",
                metadata={
                    "cart_id": str(locked_cart.id),
                    "validated_cart_version": validated_cart_version,
                    "current_cart_version": current_cart_version,
                    "reason": "CART_CHANGED_BEFORE_PAYMENT",
                },
                commit=True,
            )

        return {
            "success": False,
            "validation": conflict_validation,
        }

    # Reuse an existing pending Razorpay order for
    # the exact same cart version and amount.
    existing_statement = (
        select(Order)
        .where(
            Order.cart_id == locked_cart.id,
            Order.cart_version == locked_cart.version,
            Order.amount_paise == locked_cart.total_paise,
            Order.status.in_(
                [
                    OrderStatus.CREATED,
                    OrderStatus.PAYMENT_PENDING,
                ]
            ),
        )
        .order_by(Order.created_at.desc())
    )

    existing_order = db.scalar(
        existing_statement
    )

    if existing_order is not None:
        db.commit()
        return {
            "success": True,
            "order": existing_order,
            "key_id": get_public_key_id(),
        }

    receipt = (
        f"oc_{locked_cart.id.hex[:12]}_{locked_cart.version}"
    )

    razorpay_order = create_razorpay_order(
        amount_paise=locked_cart.total_paise,
        receipt=receipt,
        notes={
            "cart_id": str(locked_cart.id),
            "session_id": str(locked_cart.session_id),
            "cart_version": str(locked_cart.version),
        },
    )

    remote_order_id = razorpay_order.get("id")

    if not remote_order_id:
        raise RuntimeError(
            "Razorpay returned an order without an id."
        )

    order = Order(
        session_id=locked_cart.session_id,
        cart_id=locked_cart.id,
        cart_version=locked_cart.version,
        amount_paise=locked_cart.total_paise,
        currency="INR",
        razorpay_order_id=remote_order_id,
        status=OrderStatus.PAYMENT_PENDING,
    )

    db.add(order)
    db.flush()

    log_event(
        db,
        session_id=locked_cart.session_id,
        event_type=AuditEventType.RAZORPAY_ORDER_CREATED,
        actor_type=AuditActorType.SYSTEM,
        message="Razorpay Test Mode order created.",
        metadata={
            "local_order_id": str(order.id),
            "razorpay_order_id": remote_order_id,
            "cart_id": str(locked_cart.id),
            "cart_version": locked_cart.version,
            "amount_paise": locked_cart.total_paise,
            "currency": "INR",
        },
        commit=False,
    )

    db.commit()
    db.refresh(order)

    return {
        "success": True,
        "order": order,
        "key_id": get_public_key_id(),
    }
def apply_recovery_replacement(
    db: Session,
    *,
    cart_id: UUID,
    old_product_id: UUID,
    replacement_product_id: UUID,
) -> dict:
    cart = get_cart_by_id(
        db,
        cart_id,
    )

    if cart is None:
        raise ValueError("Cart not found.")

    old_item = next(
        (
            item
            for item in cart.items
            if item.product_id == old_product_id
        ),
        None,
    )

    if old_item is None:
        raise ValueError(
            "Affected product is not in the cart."
        )

    previous_cart_version = cart.version
    previous_total_paise = cart.total_paise
    recovery_reason = "RECOVERY_REPLACEMENT"
    affected_product = _get_product(
        db,
        old_product_id,
    )

    if affected_product is None:
        recovery_reason = "PRODUCT_NOT_FOUND"
    elif not affected_product.is_active:
        recovery_reason = "PRODUCT_INACTIVE"
    elif affected_product.stock_quantity < old_item.quantity:
        recovery_reason = "PRODUCT_OUT_OF_STOCK"
    elif affected_product.price_paise != old_item.unit_price_paise:
        recovery_reason = "PRICE_CHANGED"

    # replace_product creates the next cart version and centrally invalidates
    # any active approval for the previous version.
    updated_cart = replace_product(
        db=db,
        cart_id=cart.id,
        old_product_id=old_product_id,
        new_product_id=replacement_product_id,
        quantity=old_item.quantity,
    )

    shopping_session = _get_session(
        db,
        updated_cart.session_id,
    )

    log_event(
        db,
        session_id=updated_cart.session_id,
        event_type=AuditEventType.RECOVERY_REPLACEMENT_APPLIED,
        actor_type=AuditActorType.USER,
        message="Recovery replacement applied to cart.",
        metadata={
            "cart_id": str(updated_cart.id),
            "old_product_id": str(old_product_id),
            "replacement_product_id": str(
                replacement_product_id
            ),
            "previous_cart_version": previous_cart_version,
            "new_cart_version": updated_cart.version,
            "previous_total_paise": previous_total_paise,
            "new_total_paise": updated_cart.total_paise,
            "reason": recovery_reason,
            "approval_required": True,
        },
        commit=True,
    )

    return {
        "cart": updated_cart,
        "session": shopping_session,
    }
