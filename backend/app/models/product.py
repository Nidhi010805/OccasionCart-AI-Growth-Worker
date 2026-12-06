"""Product catalog ORM model.

Defines the merchant product catalog that future AI shopping tools will
search over. Prices are always stored as integer paise — never floats.
"""

import enum
import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Enum, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class ProductCategory(str, enum.Enum):
    """Controlled set of merchant product categories."""

    JEWELLERY = "JEWELLERY"
    FOOTWEAR = "FOOTWEAR"
    CLUTCH = "CLUTCH"
    MAKEUP = "MAKEUP"
    ACCESSORY = "ACCESSORY"
    OUTFIT = "OUTFIT"


class Product(Base):
    """A single merchant catalog item.

    This table is the single source of truth that AI shopping agents will
    later query via `product_service.search_products()`. Products are never
    invented by the AI — only real rows in this table may be recommended.
    """

    __tablename__ = "products"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    sku: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    category: Mapped[ProductCategory] = mapped_column(
        Enum(ProductCategory, name="product_category"), index=True, nullable=False
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    price_paise: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="INR", server_default="INR")

    primary_color: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    secondary_colors: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    style_tags: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    occasion_tags: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    material: Mapped[str | None] = mapped_column(String(128), nullable=True)

    stock_quantity: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    image_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true", index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:  # pragma: no cover - debugging helper
        return f"<Product sku={self.sku!r} name={self.name!r}>"