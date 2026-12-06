"""Product-related request/response schemas (Pydantic v2)."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.product import ProductCategory

DEFAULT_LIMIT = 20
MAX_LIMIT = 100


class ProductBase(BaseModel):
    """Fields shared by product create and read schemas."""

    sku: str = Field(..., min_length=1, max_length=64)
    name: str = Field(..., min_length=1, max_length=255)
    category: ProductCategory
    description: str | None = None
    price_paise: int = Field(..., gt=0)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    primary_color: str | None = None
    secondary_colors: list[str] | None = None
    style_tags: list[str] | None = None
    occasion_tags: list[str] | None = None
    material: str | None = None
    stock_quantity: int = Field(default=0, ge=0)
    image_url: str | None = None
    is_active: bool = True

    @field_validator("sku", "name")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("must not be empty")
        return value

    @field_validator("currency")
    @classmethod
    def _currency_inr_only(cls, value: str) -> str:
        if value.upper() != "INR":
            raise ValueError("only INR is supported currently")
        return value.upper()


class ProductCreate(ProductBase):
    """Schema used by the seed script to create a product."""

    pass


class ProductRead(ProductBase):
    """Schema returned to API consumers for a single product."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class ProductListResponse(BaseModel):
    """Paginated list of products."""

    model_config = ConfigDict(from_attributes=True)

    items: list[ProductRead]
    total: int
    limit: int
    offset: int


class ProductSearchParams(BaseModel):
    """Query parameters accepted by the product listing/search endpoints."""

    category: ProductCategory | None = None
    min_price_paise: int | None = Field(default=None, ge=0)
    max_price_paise: int | None = Field(default=None, ge=0)
    primary_color: str | None = None
    occasion: str | None = None
    style: str | None = None
    material: str | None = None
    in_stock: bool | None = None
    is_active: bool | None = None
    query: str | None = None
    limit: int = Field(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT)
    offset: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def _validate_price_range(self) -> "ProductSearchParams":
        if (
            self.min_price_paise is not None
            and self.max_price_paise is not None
            and self.min_price_paise > self.max_price_paise
        ):
            raise ValueError("min_price_paise must not be greater than max_price_paise")
        return self