from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session


from app.core.database import get_db
from app.schemas.analytics import (
    MerchantAnalyticsRead,
)
from app.services.analytics_service import (
    get_merchant_analytics,
)


router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"],
)


@router.get(
    "/overview",
    response_model=MerchantAnalyticsRead,
    summary="Get merchant analytics dashboard",
)
def merchant_analytics(
    recent_limit: int = Query(
        default=10,
        ge=1,
        le=50,
    ),
    db: Session = Depends(get_db),
) -> MerchantAnalyticsRead:
    result = get_merchant_analytics(
        db,
        recent_limit=recent_limit,
    )

    return MerchantAnalyticsRead(
        **result,
    )