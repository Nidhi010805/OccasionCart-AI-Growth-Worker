from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, Field


class CartItemAdd(BaseModel):
    product_id: UUID

    quantity: int = Field(
        default=1,
        ge=1,
        le=10,
    )

    source: str = Field(
        default="user",
    )


class CartItemReplace(BaseModel):
    old_product_id: UUID
    new_product_id: UUID

    quantity: int = Field(
        default=1,
        ge=1,
        le=10,
    )

    source: str = Field(
        default="user",
    )


class CartItemRead(BaseModel):
    id: UUID
    product_id: UUID

    quantity: int

    unit_price_paise: int
    line_total_paise: int

    product_name: str | None = None
    product_sku: str | None = None
    product_category: str | None = None

    primary_color: str | None = None
    image_url: str | None = None


class CartRead(BaseModel):
    id: UUID
    session_id: UUID

    version: int
    status: str

    total_paise: int
    budget_paise: int
    remaining_paise: int

    within_budget: bool

    items: list[CartItemRead] = Field(
        default_factory=list,
    )

    created_at: object | None = None
    updated_at: object | None = None