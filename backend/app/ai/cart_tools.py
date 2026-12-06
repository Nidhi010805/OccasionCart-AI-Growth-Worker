from __future__ import annotations

from sqlalchemy.orm import Session

from app.ai.schemas import (
    AgentCartItemRead,
    AgentCartRead,
    CompleteLookPlan,
    ShoppingIntent,
)
from app.models.audit_event import (
    AuditActorType,
    AuditEventType,
)
from app.schemas.shopping_session import ShoppingSessionCreate
from app.services.audit_service import log_event
from app.services.cart_service import (
    create_cart,
    get_cart_by_id,
)
from app.services.session_service import (
    create_session,
    get_session_by_id,
)


class AgentCartBuildError(Exception):
    pass


def cart_to_agent_schema(
    db: Session,
    cart,
) -> AgentCartRead:
    shopping_session = get_session_by_id(
        db,
        cart.session_id,
    )

    if shopping_session is None:
        raise AgentCartBuildError(
            "Shopping session not found."
        )

    items: list[AgentCartItemRead] = []

    for item in cart.items:
        product = item.product

        if product is None:
            continue

        category = product.category

        if hasattr(
            category,
            "value",
        ):
            category = category.value

        items.append(
            AgentCartItemRead(
                product_id=product.id,
                sku=product.sku,
                name=product.name,
                category=str(category),
                quantity=item.quantity,
                unit_price_paise=item.unit_price_paise,
                line_total_paise=(
                    item.unit_price_paise
                    * item.quantity
                ),
                primary_color=(
                    product.primary_color
                ),
                image_url=(
                    product.image_url
                ),
            )
        )

    remaining = (
        shopping_session.budget_paise
        - cart.total_paise
    )

    return AgentCartRead(
        session_id=shopping_session.id,
        cart_id=cart.id,
        cart_version=cart.version,
        total_paise=cart.total_paise,
        budget_paise=(
            shopping_session.budget_paise
        ),
        remaining_paise=remaining,
        within_budget=(
            remaining >= 0
        ),
        items=items,
    )


def create_session_and_cart_from_plan(
    db: Session,
    *,
    raw_prompt: str,
    intent: ShoppingIntent,
    plan: CompleteLookPlan,
) -> AgentCartRead:
    """Create a session and an EMPTY transactional cart.

    Recommendations are advisory only.

    A product becomes part of transactional cart state only after
    the shopper explicitly selects it from the recommendation UI.
    """

    if intent.budget_paise is None:
        raise AgentCartBuildError(
            "Budget is required to create a cart."
        )

    session = create_session(
        db,
        ShoppingSessionCreate(
            raw_user_prompt=raw_prompt,
            budget_paise=(
                intent.budget_paise
            ),
            occasion=intent.occasion,
            event_time=intent.event_time,
            style_preferences=(
                intent.style_preferences
            ),
            priority_categories=[
                str(category)
                for category
                in intent.priority_categories
            ],
            existing_outfit_type=(
                intent.existing_outfit_type
            ),
            existing_outfit_color=(
                intent.existing_outfit_color
            ),
            outfit_image_url=None,
        ),
    )

    log_event(
        db,
        session_id=session.id,
        event_type=(
            AuditEventType.INTENT_PARSED
        ),
        actor_type=(
            AuditActorType.AGENT
        ),
        message=(
            "Shopping intent understood: "
            f"{intent.occasion}"
        ),
        metadata={
            "occasion": intent.occasion,
            "budget_paise": (
                intent.budget_paise
            ),
            "event_time": (
                intent.event_time
            ),
            "priority_categories": [
                str(category)
                for category
                in intent.priority_categories
            ],
            "requested_categories": [
                str(category)
                for category
                in intent.requested_categories
            ],
            "requested_product_types": (
                intent.requested_product_types
            ),
            "style_preferences": (
                intent.style_preferences
            ),
        },
        commit=False,
    )

    recommendation_categories = sorted(
        {
            product.category
            for product
            in plan.recommendations
        }
    )

    log_event(
        db,
        session_id=session.id,
        event_type=(
            AuditEventType.PLAN_CREATED
        ),
        actor_type=(
            AuditActorType.AGENT
        ),
        message=(
            "Human-in-the-loop recommendation board "
            "created with "
            f"{len(plan.recommendations)} "
            "catalog choices."
        ),
        metadata={
            "selected_product_count": 0,
            "recommendation_count": (
                len(plan.recommendations)
            ),
            "recommendation_categories": (
                recommendation_categories
            ),
            "budget_paise": (
                plan.budget_paise
            ),
            "remaining_paise": (
                plan.remaining_paise
            ),
            "within_budget": (
                plan.within_budget
            ),
            "explanation": (
                plan.explanation
            ),
            "requires_explicit_selection": (
                True
            ),
        },
        commit=False,
    )

    # ---------------------------------------------------------------
    # Critical consent boundary
    # ---------------------------------------------------------------
    #
    # OLD:
    # for product in plan.products:
    #     add_product(...)
    #
    # NEW:
    # The cart starts EMPTY.
    #
    # Recommendation != cart consent.
    # ---------------------------------------------------------------

    cart = create_cart(
        db,
        session.id,
    )

    # Existing optional cross-sell audit support is retained.
    # Initial multi-option planning currently returns no cross-sell
    # suggestions, so this normally won't fire until such suggestions
    # are deliberately generated later.
    if plan.cross_sell_suggestions:
        log_event(
            db,
            session_id=session.id,
            event_type=(
                AuditEventType.CROSS_SELL_OFFERED
            ),
            actor_type=(
                AuditActorType.AGENT
            ),
            message=(
                "Optional complementary products "
                "were offered."
            ),
            metadata={
                "cart_id": str(
                    cart.id
                ),
                "cart_version": (
                    cart.version
                ),
                "remaining_budget_paise": (
                    intent.budget_paise
                ),
                "suggestions": [
                    {
                        "product_id": str(
                            product.product_id
                        ),
                        "sku": product.sku,
                        "category": (
                            product.category
                        ),
                        "price_paise": (
                            product.price_paise
                        ),
                        "reason": (
                            product.reason
                        ),
                    }
                    for product
                    in plan.cross_sell_suggestions
                ],
            },
            commit=True,
        )

    cart = get_cart_by_id(
        db,
        cart.id,
    )

    if cart is None:
        raise AgentCartBuildError(
            "Unable to load generated cart."
        )

    return cart_to_agent_schema(
        db,
        cart,
    )