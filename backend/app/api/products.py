"""Product catalog routes."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.product import ProductCategory
from app.schemas.product import DEFAULT_LIMIT, MAX_LIMIT, ProductListResponse, ProductRead
from app.services import product_service

router = APIRouter(prefix="/products", tags=["Products"])


def _not_found_error() -> HTTPException:
    return HTTPException(
        status_code=404,
        detail={
            "error": {
                "code": "PRODUCT_NOT_FOUND",
                "message": "Product not found.",
            }
        },
    )


def _validate_price_range(min_price_paise: int | None, max_price_paise: int | None) -> None:
    if (
        min_price_paise is not None
        and max_price_paise is not None
        and min_price_paise > max_price_paise
    ):
        raise HTTPException(
            status_code=422,
            detail={
                "error": {
                    "code": "INVALID_PRICE_RANGE",
                    "message": "min_price_paise must not be greater than max_price_paise.",
                }
            },
        )


@router.get(
    "",
    response_model=ProductListResponse,
    summary="List products",
    description="Return a paginated list of active and inactive catalog products, "
    "with the same optional filters as /products/search.",
)
def list_products(
    db: Session = Depends(get_db),
    category: ProductCategory | None = Query(None, description="Exact category match."),
    min_price_paise: int | None = Query(None, ge=0, description="Minimum price in paise."),
    max_price_paise: int | None = Query(None, ge=0, description="Maximum price in paise."),
    primary_color: str | None = Query(None, description="Case-insensitive primary color match."),
    occasion: str | None = Query(None, description="Occasion tag the product must contain."),
    style: str | None = Query(None, description="Style tag the product must contain."),
    material: str | None = Query(None, description="Case-insensitive partial material match."),
    in_stock: bool | None = Query(None, description="If true, only products with stock > 0."),
    is_active: bool | None = Query(None, description="Filter by active/inactive status."),
    query: str | None = Query(None, description="Free-text search over name/description/sku."),
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT, description="Page size (max 100)."),
    offset: int = Query(0, ge=0, description="Number of items to skip."),
) -> ProductListResponse:
    """List catalog products with pagination and optional filters."""
    _validate_price_range(min_price_paise, max_price_paise)

    items, total = product_service.search_products(
        db=db,
        category=category,
        min_price_paise=min_price_paise,
        max_price_paise=max_price_paise,
        primary_color=primary_color,
        occasion=occasion,
        style=style,
        material=material,
        in_stock=in_stock,
        is_active=is_active,
        query=query,
        limit=limit,
        offset=offset,
    )
    return ProductListResponse(items=items, total=total, limit=limit, offset=offset)


@router.get(
    "/search",
    response_model=ProductListResponse,
    summary="Search products",
    description="Search the catalog with the full set of filters. Intended to back "
    "both the storefront UI and future AI tool-calling.",
)
def search_products(
    db: Session = Depends(get_db),
    category: ProductCategory | None = Query(None, description="Exact category match."),
    min_price_paise: int | None = Query(None, ge=0, description="Minimum price in paise."),
    max_price_paise: int | None = Query(None, ge=0, description="Maximum price in paise."),
    primary_color: str | None = Query(None, description="Case-insensitive primary color match."),
    occasion: str | None = Query(None, description="Occasion tag the product must contain."),
    style: str | None = Query(None, description="Style tag the product must contain."),
    material: str | None = Query(None, description="Case-insensitive partial material match."),
    in_stock: bool | None = Query(None, description="If true, only products with stock > 0."),
    is_active: bool | None = Query(None, description="Filter by active/inactive status."),
    query: str | None = Query(None, description="Free-text search over name/description/sku."),
    limit: int = Query(DEFAULT_LIMIT, ge=1, le=MAX_LIMIT, description="Page size (max 100)."),
    offset: int = Query(0, ge=0, description="Number of items to skip."),
) -> ProductListResponse:
    """Search catalog products. Same behavior as GET /products, kept as a
    dedicated endpoint for a clearer future AI tool-calling contract."""
    _validate_price_range(min_price_paise, max_price_paise)

    items, total = product_service.search_products(
        db=db,
        category=category,
        min_price_paise=min_price_paise,
        max_price_paise=max_price_paise,
        primary_color=primary_color,
        occasion=occasion,
        style=style,
        material=material,
        in_stock=in_stock,
        is_active=is_active,
        query=query,
        limit=limit,
        offset=offset,
    )
    return ProductListResponse(items=items, total=total, limit=limit, offset=offset)


@router.get(
    "/sku/{sku}",
    response_model=ProductRead,
    summary="Get product by SKU",
    description="Return a single product by its unique SKU.",
    responses={404: {"description": "Product not found."}},
)
def get_product_by_sku(sku: str, db: Session = Depends(get_db)) -> ProductRead:
    """Return a single product by SKU, or 404."""
    product = product_service.get_product_by_sku(db, sku)
    if product is None:
        raise _not_found_error()
    return product


@router.get(
    "/{product_id}",
    response_model=ProductRead,
    summary="Get product by ID",
    description="Return a single product by its UUID primary key.",
    responses={404: {"description": "Product not found."}},
)
def get_product(product_id: uuid.UUID, db: Session = Depends(get_db)) -> ProductRead:
    """Return a single product by ID, or 404."""
    product = product_service.get_product_by_id(db, product_id)
    if product is None:
        raise _not_found_error()
    return product