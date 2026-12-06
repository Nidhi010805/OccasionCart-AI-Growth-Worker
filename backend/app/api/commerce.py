from __future__ import annotations

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.product import ProductCategory
from app.schemas.commerce import (
    AgentCatalogItem,
    AgentCatalogRead,
    AgentExecuteRead,
    AgentExecuteRequest,
    AgentQuoteRead,
    AgentQuoteRequest,
    MerchantManifestRead,
)
from app.services import product_service
from app.services.commerce_service import (
    AgentAuthorizationRequiredError,
    AgentCommerceError,
    AgentQuoteBlockedError,
    AgentQuoteChangedError,
    build_quote,
    execute_authorized_quote,
    merchant_manifest,
)
from app.services.razorpay_service import (
    RazorpayConfigurationError,
    RazorpayOrderCreationError,
)


router = APIRouter(
    prefix="/commerce",
    tags=["Agentic Commerce"],
)


@router.get(
    "/manifest",
    response_model=MerchantManifestRead,
)
def get_manifest() -> MerchantManifestRead:
    return MerchantManifestRead(
        **merchant_manifest()
    )


@router.get(
    "/catalog",
    response_model=AgentCatalogRead,
)
def get_agent_catalog(
    category: ProductCategory | None = None,
    query: str | None = None,
    limit: int = Query(
        default=50,
        ge=1,
        le=100,
    ),
    offset: int = Query(
        default=0,
        ge=0,
    ),
    db: Session = Depends(get_db),
) -> AgentCatalogRead:
    products, total = (
        product_service.search_products(
            db=db,
            category=category,
            query=query,
            in_stock=True,
            is_active=True,
            limit=limit,
            offset=offset,
        )
    )

    return AgentCatalogRead(
        merchant="OccasionCart AI",
        currency="INR",
        total=total,
        items=[
            AgentCatalogItem(
                product_id=p.id,
                sku=p.sku,
                name=p.name,
                category=p.category.value,
                description=p.description,
                price_paise=p.price_paise,
                currency=p.currency,
                in_stock=p.stock_quantity > 0,
                available_quantity=p.stock_quantity,
                primary_color=p.primary_color,
                style_tags=p.style_tags or [],
                occasion_tags=p.occasion_tags or [],
                material=p.material,
                image_url=p.image_url,
            )
            for p in products
        ],
    )


@router.post(
    "/quote",
    response_model=AgentQuoteRead,
)
def create_agent_quote(
    payload: AgentQuoteRequest,
    db: Session = Depends(get_db),
) -> AgentQuoteRead:
    quote = build_quote(
        db,
        payload,
    )

    return AgentQuoteRead(
        quote_id=quote.quote_id,
        amount_paise=quote.amount_paise,
        max_amount_paise=quote.max_amount_paise,
        within_delegated_limit=quote.within_delegated_limit,
        executable=quote.executable,
        lines=quote.lines,
        blocked_reasons=quote.blocked_reasons,
        explanation=(
            "Quote is bounded by the delegated spend limit "
            "and will be revalidated before execution."
            if quote.executable
            else
            "Quote is blocked; no money action can be taken "
            "until all reasons are resolved."
        ),
    )


@router.post(
    "/execute",
    response_model=AgentExecuteRead,
    status_code=status.HTTP_201_CREATED,
)
def execute_agent_purchase(
    payload: AgentExecuteRequest,
    db: Session = Depends(get_db),
) -> AgentExecuteRead:
    quote_request = AgentQuoteRequest(
        items=payload.items,
        max_amount_paise=payload.max_amount_paise,
    )

    try:
        result = execute_authorized_quote(
            db,
            request=quote_request,
            quote_id=payload.quote_id,
            buyer_authorized=payload.buyer_authorized,
            buyer_reference=payload.buyer_reference,
        )

    except AgentAuthorizationRequiredError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": exc.code,
                "message": str(exc),
            },
        )

    except AgentQuoteChangedError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": exc.code,
                "message": str(exc),
                "retryable": True,
            },
        )

    except AgentQuoteBlockedError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": exc.code,
                "message": str(exc),
            },
        )

    except RazorpayConfigurationError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "RAZORPAY_NOT_CONFIGURED",
                "message": (
                    "Razorpay Test Mode keys are not configured; "
                    "no order was created."
                ),
            },
        )

    except RazorpayOrderCreationError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={
                "code": "RAZORPAY_ORDER_CREATION_FAILED",
                "message": (
                    "Razorpay Test Mode order creation failed gracefully."
                ),
            },
        )

    except AgentCommerceError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": exc.code,
                "message": str(exc),
            },
        )

    session = result["session"]
    cart = result["cart"]
    approval = result["approval"]
    order = result["order"]

    return AgentExecuteRead(
        success=True,
        session_id=session.id,
        cart_id=cart.id,
        cart_version=order.cart_version,
        approval_id=approval.id,
        local_order_id=order.id,
        razorpay_order_id=order.razorpay_order_id,
        razorpay_key_id=result["key_id"],
        amount_paise=order.amount_paise,
        currency=order.currency,
        status=order.status.value,
        audit_path=(
            f"/api/v1/merchant/sessions/"
            f"{session.id}/audit"
        ),
        explanation=(
            "Authorized quote was revalidated, approved as an exact "
            "cart snapshot, and converted into a Razorpay Test Mode order. "
            "Payment still requires Razorpay checkout and server-side "
            "signature verification."
        ),
    )