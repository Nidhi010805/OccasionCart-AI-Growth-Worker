from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.approval import (
    Approval,
    ApprovalStatus,
)
from app.models.cart import Cart
from app.models.shopping_session import (
    ShoppingSession,
)
from app.services.policy_service import (
    enforce_policy,
    validate_budget,
)
from app.models.audit_event import (
    AuditActorType,
    AuditEventType,
)
from app.services.audit_service import log_event


class ApprovalError(Exception):
    """Base approval error."""


class CartNotFoundForApprovalError(
    ApprovalError
):
    pass


class SessionNotFoundForApprovalError(
    ApprovalError
):
    pass


class EmptyCartApprovalError(
    ApprovalError
):
    pass


class ApprovalNotFoundError(
    ApprovalError
):
    pass


def get_cart(
    db: Session,
    cart_id: UUID,
) -> Cart | None:
    return db.scalar(
        select(
            Cart
        ).where(
            Cart.id == cart_id
        )
    )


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


def get_active_approval(
    db: Session,
    cart_id: UUID,
) -> Approval | None:
    statement = (
        select(Approval)
        .where(
            Approval.cart_id
            == cart_id,
            Approval.status
            == ApprovalStatus.ACTIVE,
        )
        .order_by(
            Approval.created_at.desc()
        )
    )

    return db.scalar(statement)


def is_cart_currently_approved(
    db: Session,
    cart_id: UUID,
) -> bool:
    """
    Return whether the current cart version
    has an active approval.

    An approval is tied to the exact cart
    version that the customer reviewed.
    """

    cart = get_cart(
        db,
        cart_id,
    )

    if cart is None:
        return False

    approval = get_active_approval(
        db,
        cart_id,
    )

    return (
        approval is not None
        and approval.cart_version
        == cart.version
    )


def get_latest_approval(
    db: Session,
    cart_id: UUID,
) -> Approval | None:
    statement = (
        select(Approval)
        .where(
            Approval.cart_id
            == cart_id
        )
        .order_by(
            Approval.created_at.desc()
        )
    )

    return db.scalar(statement)


def invalidate_active_approval(
    db: Session,
    cart_id: UUID,
    *,
    commit: bool = True,
) -> Approval | None:
    approval = get_active_approval(
        db,
        cart_id,
    )

    if approval is None:
        return None

    approval.status = (
        ApprovalStatus.INVALIDATED
    )

    approval.invalidated_at = (
        datetime.now(
            timezone.utc
        )
    )

    db.add(
        approval
    )

    log_event(
        db,
        session_id=(
            approval.session_id
        ),
        event_type=(
            AuditEventType
            .APPROVAL_INVALIDATED
        ),
        actor_type=(
            AuditActorType.SYSTEM
        ),
        message=(
            "Previous cart approval invalidated "
            "because cart state changed."
        ),
        metadata={
            "approval_id": str(
                approval.id
            ),
            "cart_id": str(
                approval.cart_id
            ),
            "approved_cart_version": (
                approval.cart_version
            ),
            "approved_amount_paise": (
                approval.approved_amount_paise
            ),
        },
        commit=False,
    )

    if commit:
        db.commit()
        db.refresh(
            approval
        )
    else:
        db.flush()

    return approval


def approve_cart(
    db: Session,
    cart_id: UUID,
    *,
    actor_type: AuditActorType = AuditActorType.USER,
) -> Approval:
    cart = get_cart(
        db,
        cart_id,
    )

    if cart is None:
        raise CartNotFoundForApprovalError

    shopping_session = get_session(
        db,
        cart.session_id,
    )

    if shopping_session is None:
        raise SessionNotFoundForApprovalError

    if cart.total_paise <= 0:
        raise EmptyCartApprovalError

    budget_result = validate_budget(
        budget_paise=(
            shopping_session.budget_paise
        ),
        proposed_total_paise=(
            cart.total_paise
        ),
    )

    enforce_policy(
        budget_result
    )

    # Only one approval may remain
    # active for a cart.
    invalidate_active_approval(
        db,
        cart.id,
        commit=False,
    )

    approval = Approval(
        session_id=(
            cart.session_id
        ),
        cart_id=cart.id,
        cart_version=(
            cart.version
        ),
        approved_amount_paise=(
            cart.total_paise
        ),
        status=(
            ApprovalStatus.ACTIVE
        ),
    )

    db.add(
        approval
    )

    # Flush first so approval.id exists
    # before audit logging.
    db.flush()

    log_event(
        db,
        session_id=(
            cart.session_id
        ),
        event_type=(
            AuditEventType.APPROVAL_GRANTED
        ),
        actor_type=actor_type,
        message=(
            "User approved the exact current cart."
        ),
        metadata={
            "approval_id": str(
                approval.id
            ),
            "cart_id": str(
                cart.id
            ),
            "cart_version": (
                cart.version
            ),
            "approved_amount_paise": (
                cart.total_paise
            ),
        },
        commit=False,
    )

    db.commit()
    db.refresh(
        approval
    )

    return approval


def mark_active_approval_used(
    db: Session,
    cart_id: UUID,
    *,
    commit: bool = True,
) -> Approval | None:
    approval = get_active_approval(
        db,
        cart_id,
    )

    if approval is None:
        return None

    approval.status = (
        ApprovalStatus.USED
    )

    approval.used_at = datetime.now(
        timezone.utc
    )

    db.add(
        approval
    )

    log_event(
        db,
        session_id=(
            approval.session_id
        ),
        event_type=(
            AuditEventType.APPROVAL_USED
        ),
        actor_type=(
            AuditActorType.SYSTEM
        ),
        message=(
            "Cart approval consumed "
            "by successful payment."
        ),
        metadata={
            "approval_id": str(
                approval.id
            ),
            "cart_id": str(
                approval.cart_id
            ),
            "cart_version": (
                approval.cart_version
            ),
            "approved_amount_paise": (
                approval.approved_amount_paise
            ),
        },
        commit=False,
    )

    if commit:
        db.commit()
        db.refresh(
            approval
        )
    else:
        db.flush()

    return approval