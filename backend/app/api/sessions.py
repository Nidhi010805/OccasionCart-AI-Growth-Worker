from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.shopping_session import (
    ShoppingSessionCreate,
    ShoppingSessionRead,
    ShoppingSessionUpdate,
)
from app.services.session_service import (
    create_session,
    get_session_by_id,
    update_session,
)


router = APIRouter(
    prefix="/sessions",
    tags=["Shopping Sessions"],
)


@router.post(
    "",
    response_model=ShoppingSessionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a shopping session",
)
def create_shopping_session(
    payload: ShoppingSessionCreate,
    db: Session = Depends(get_db),
) -> ShoppingSessionRead:
    """
    Start a new OccasionCart shopping journey.

    Structured context is supplied directly for now.

    A future AI phase will extract these fields automatically
    from natural-language shopping requests.
    """

    return create_session(
        db=db,
        data=payload,
    )


@router.get(
    "/{session_id}",
    response_model=ShoppingSessionRead,
    summary="Get a shopping session",
)
def get_shopping_session(
    session_id: UUID,
    db: Session = Depends(get_db),
) -> ShoppingSessionRead:
    shopping_session = get_session_by_id(
        db=db,
        session_id=session_id,
    )

    if shopping_session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "SESSION_NOT_FOUND",
                "message": "Shopping session not found.",
            },
        )

    return shopping_session


@router.patch(
    "/{session_id}",
    response_model=ShoppingSessionRead,
    summary="Update shopping session context",
)
def update_shopping_session(
    session_id: UUID,
    payload: ShoppingSessionUpdate,
    db: Session = Depends(get_db),
) -> ShoppingSessionRead:
    shopping_session = get_session_by_id(
        db=db,
        session_id=session_id,
    )

    if shopping_session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "SESSION_NOT_FOUND",
                "message": "Shopping session not found.",
            },
        )

    return update_session(
        db=db,
        session=shopping_session,
        data=payload,
    )