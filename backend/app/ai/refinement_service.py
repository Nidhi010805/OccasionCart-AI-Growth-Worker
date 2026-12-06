from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.intent_service import _get_model
from app.ai.prompts import REFINEMENT_SYSTEM_PROMPT
from app.ai.schemas import RefinementIntent
from app.models.product import Product, ProductCategory
from app.services.cart_service import (
    add_product,
    get_cart_by_session,
    remove_product,
    replace_product,
)
from app.services.session_service import (
    get_session_by_id,
)


class RefinementError(Exception):
    pass


class RefinementCartNotFoundError(RefinementError):
    pass


class RefinementCategoryNotFoundError(RefinementError):
    pass


class RefinementCandidateNotFoundError(RefinementError):
    pass


def parse_refinement_intent(
    message: str,
) -> RefinementIntent:
    model = _get_model()

    structured = model.with_structured_output(
        RefinementIntent
    )

    try:
        result = structured.invoke(
            [
                {
                    "role": "system",
                    "content": REFINEMENT_SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": message,
                },
            ]
        )
    except Exception as exc:
        raise RefinementError(
            "Unable to understand refinement request."
        ) from exc

    if isinstance(result, RefinementIntent):
        return result

    return RefinementIntent.model_validate(
        result
    )


def _category_value(
    product: Product,
) -> str:
    category = product.category

    if hasattr(category, "value"):
        return category.value

    return str(category)


def _find_item_for_category(
    cart,
    category: str,
):
    for item in cart.items:
        product = item.product

        if product is None:
            continue

        if _category_value(product) == category:
            return item

    return None


def _candidate_query(
    *,
    category: str,
    exclude_product_id,
):
    category_enum = ProductCategory(category)

    return select(Product).where(
        Product.category == category_enum,
        Product.id != exclude_product_id,
        Product.is_active.is_(True),
        Product.stock_quantity > 0,
    )


def _style_score(
    product: Product,
    desired_styles: list[str],
) -> int:
    desired = {
        value.lower()
        for value in desired_styles
    }

    if not desired:
        return 0

    product_styles = {
        value.lower()
        for value in (
            product.style_tags or []
        )
    }

    return len(
        desired & product_styles
    )


def _find_replacement_candidate(
    db: Session,
    *,
    cart,
    shopping_session,
    item,
    refinement: RefinementIntent,
) -> Product | None:
    current_product = item.product

    if current_product is None:
        return None

    old_line_total = (
        item.unit_price_paise
        * item.quantity
    )

    available_for_category = (
        shopping_session.budget_paise
        - (
            cart.total_paise
            - old_line_total
        )
    )

    max_unit_price = (
        available_for_category
        // item.quantity
    )

    statement = _candidate_query(
        category=refinement.category,
        exclude_product_id=current_product.id,
    )

    statement = statement.where(
        Product.price_paise
        <= max_unit_price
    )

    if refinement.action == "UPGRADE_CATEGORY":
        statement = statement.where(
            Product.price_paise
            > current_product.price_paise
        )

    elif refinement.action == "CHEAPER_CATEGORY":
        statement = statement.where(
            Product.price_paise
            < current_product.price_paise
        )

    products = list(
        db.scalars(statement).all()
    )

    if not products:
        return None

    if refinement.action == "UPGRADE_CATEGORY":
        products.sort(
            key=lambda product: (
                _style_score(
                    product,
                    refinement.desired_styles,
                ),
                product.price_paise,
            ),
            reverse=True,
        )

    elif refinement.action == "CHEAPER_CATEGORY":
        products.sort(
            key=lambda product: (
                -_style_score(
                    product,
                    refinement.desired_styles,
                ),
                product.price_paise,
            )
        )

    else:
        products.sort(
            key=lambda product: (
                -_style_score(
                    product,
                    refinement.desired_styles,
                ),
                abs(
                    product.price_paise
                    - current_product.price_paise
                ),
            )
        )

    return products[0]


def apply_refinement(
    db: Session,
    *,
    session_id,
    refinement: RefinementIntent,
):
    shopping_session = get_session_by_id(
        db,
        session_id,
    )

    if shopping_session is None:
        raise RefinementCartNotFoundError(
            "Shopping session not found."
        )

    cart = get_cart_by_session(
        db,
        session_id,
    )

    if cart is None:
        raise RefinementCartNotFoundError(
            "Cart not found."
        )

    if refinement.action == "NO_CHANGE":
        return cart

    if refinement.category is None:
        raise RefinementCategoryNotFoundError(
            "A category is required."
        )

    category = str(
        refinement.category
    )

    item = _find_item_for_category(
        cart,
        category,
    )

    if refinement.action == "REMOVE_CATEGORY":
        if item is None:
            raise RefinementCategoryNotFoundError(
                f"{category} is not present in the cart."
            )

        return remove_product(
            db=db,
            cart_id=cart.id,
            product_id=item.product_id,
        )

    if item is None:
        # Category is not yet in cart.
        statement = select(Product).where(
            Product.category == ProductCategory(
                category
            ),
            Product.is_active.is_(True),
            Product.stock_quantity > 0,
            Product.price_paise
            <= (
                shopping_session.budget_paise
                - cart.total_paise
            ),
        )

        products = list(
            db.scalars(statement).all()
        )

        if not products:
            raise RefinementCandidateNotFoundError

        products.sort(
            key=lambda product: (
                -_style_score(
                    product,
                    refinement.desired_styles,
                ),
                product.price_paise,
            )
        )

        candidate = products[0]

        return add_product(
            db=db,
            cart_id=cart.id,
            product_id=candidate.id,
            quantity=1,
        )

    candidate = _find_replacement_candidate(
        db,
        cart=cart,
        shopping_session=shopping_session,
        item=item,
        refinement=refinement,
    )

    if candidate is None:
        raise RefinementCandidateNotFoundError(
            "No safe catalog replacement was found."
        )

    return replace_product(
        db=db,
        cart_id=cart.id,
        old_product_id=item.product_id,
        new_product_id=candidate.id,
        quantity=item.quantity,
    )


def refine_cart_from_message(
    db: Session,
    *,
    session_id,
    message: str,
):
    refinement = parse_refinement_intent(
        message
    )

    cart = apply_refinement(
        db,
        session_id=session_id,
        refinement=refinement,
    )

    return refinement, cart