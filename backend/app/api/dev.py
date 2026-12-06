from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy import select
from sqlalchemy.orm import (
    Session,
    selectinload,
)

from app.core.config import get_settings
from app.core.database import get_db
from app.models.cart import Cart
from app.models.product import Product
from app.models.shopping_session import (
    ShoppingSession,
)


router = APIRouter(
    prefix="/dev",
    tags=["Development"],
)


def _ensure_development() -> None:
    settings = get_settings()

    if settings.app_env != "development":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Not found.",
        )


def _get_product_or_404(
    db: Session,
    product_id: UUID,
) -> Product:
    product = db.scalar(
        select(Product).where(
            Product.id == product_id
        )
    )

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "PRODUCT_NOT_FOUND",
                "message": "Product not found.",
            },
        )

    return product


@router.get(
    "/sessions/{session_id}/commerce-state",
    summary=(
        "Get development commerce state "
        "for a session"
    ),
)
def get_session_commerce_state(
    session_id: UUID,
    db: Session = Depends(get_db),
):
    """
    Return only safe catalog/cart fields
    needed by the local demo controls.

    This endpoint is intentionally unavailable
    outside development.

    Simply opening the merchant session page
    does not mutate commerce state.
    """

    _ensure_development()

    shopping_session = db.scalar(
        select(ShoppingSession).where(
            ShoppingSession.id == session_id
        )
    )

    if shopping_session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "SESSION_NOT_FOUND",
                "message": (
                    "Shopping session not found."
                ),
            },
        )

    cart = db.scalar(
        select(Cart)
        .options(
            selectinload(Cart.items)
        )
        .where(
            Cart.session_id == session_id
        )
    )

    if cart is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "CART_NOT_FOUND",
                "message": (
                    "Cart not found for this session."
                ),
            },
        )

    products: list[dict] = []

    for item in cart.items:
        product = _get_product_or_404(
            db,
            item.product_id,
        )

        category = product.category

        if hasattr(
            category,
            "value",
        ):
            category = category.value

        products.append(
            {
                "product_id": str(
                    product.id
                ),
                "sku": product.sku,
                "name": product.name,
                "category": str(
                    category
                ),
                "quantity": (
                    item.quantity
                ),
                "snapshot_price_paise": (
                    item.unit_price_paise
                ),
                "current_price_paise": (
                    product.price_paise
                ),
                "stock_quantity": (
                    product.stock_quantity
                ),
                "is_active": (
                    product.is_active
                ),
            }
        )

    return {
        "development_mode": True,
        "session_id": str(
            shopping_session.id
        ),
        "cart_id": str(
            cart.id
        ),
        "cart_version": (
            cart.version
        ),
        "cart_status": (
            cart.status.value
            if hasattr(
                cart.status,
                "value",
            )
            else str(
                cart.status
            )
        ),
        "cart_total_paise": (
            cart.total_paise
        ),
        "budget_paise": (
            shopping_session
            .budget_paise
        ),
        "products": products,
    }


@router.post(
    (
        "/products/{product_id}"
        "/simulate-out-of-stock"
    ),
    summary=(
        "Simulate product going out of stock"
    ),
)
def simulate_out_of_stock(
    product_id: UUID,
    db: Session = Depends(get_db),
):
    _ensure_development()

    product = _get_product_or_404(
        db,
        product_id,
    )

    previous_stock = (
        product.stock_quantity
    )

    product.stock_quantity = 0

    db.add(product)
    db.commit()
    db.refresh(product)

    return {
        "product_id": str(
            product.id
        ),
        "previous_stock": (
            previous_stock
        ),
        "new_stock": (
            product.stock_quantity
        ),
    }


@router.post(
    (
        "/products/{product_id}"
        "/restore-stock"
    ),
    summary=(
        "Restore product stock for "
        "development demo"
    ),
)
def restore_stock(
    product_id: UUID,
    stock_quantity: int = Query(
        default=10,
        ge=1,
        le=100000,
    ),
    db: Session = Depends(get_db),
):
    _ensure_development()

    product = _get_product_or_404(
        db,
        product_id,
    )

    previous_stock = (
        product.stock_quantity
    )

    product.stock_quantity = (
        stock_quantity
    )

    db.add(product)
    db.commit()
    db.refresh(product)

    return {
        "product_id": str(
            product.id
        ),
        "previous_stock": (
            previous_stock
        ),
        "new_stock": (
            product.stock_quantity
        ),
    }


@router.post(
    (
        "/products/{product_id}"
        "/simulate-price-change"
    ),
    summary=(
        "Simulate product price change"
    ),
)
def simulate_price_change(
    product_id: UUID,
    new_price_paise: int = Query(
        ...,
        gt=0,
    ),
    db: Session = Depends(get_db),
):
    _ensure_development()

    product = _get_product_or_404(
        db,
        product_id,
    )

    old_price = (
        product.price_paise
    )

    product.price_paise = (
        new_price_paise
    )

    db.add(product)
    db.commit()
    db.refresh(product)

    return {
        "product_id": str(
            product.id
        ),
        "old_price_paise": (
            old_price
        ),
        "new_price_paise": (
            product.price_paise
        ),
    }