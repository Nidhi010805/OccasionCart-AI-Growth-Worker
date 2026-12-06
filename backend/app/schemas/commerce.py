from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class CommerceCapability(BaseModel):
    name: str
    method: str
    path: str
    money_action: bool = False
    requires_authorization: bool = False


class MerchantManifestRead(BaseModel):
    merchant: str
    protocol_version: str
    mode: Literal["test"] = "test"
    currency: Literal["INR"] = "INR"
    settlement_provider: str
    agent_readable_catalog: bool
    capabilities: list[CommerceCapability]
    guardrails: list[str]
    auditability: list[str]


class AgentCatalogItem(BaseModel):
    product_id: UUID
    sku: str
    name: str
    category: str
    description: str | None = None
    price_paise: int
    currency: str
    in_stock: bool
    available_quantity: int
    primary_color: str | None = None
    style_tags: list[str] = Field(default_factory=list)
    occasion_tags: list[str] = Field(default_factory=list)
    material: str | None = None
    image_url: str | None = None


class AgentCatalogRead(BaseModel):
    merchant: str
    currency: str
    items: list[AgentCatalogItem]
    total: int


class QuoteItemRequest(BaseModel):
    sku: str = Field(..., min_length=1, max_length=64)
    quantity: int = Field(default=1, ge=1, le=10)


class AgentQuoteRequest(BaseModel):
    items: list[QuoteItemRequest] = Field(..., min_length=1, max_length=20)
    max_amount_paise: int = Field(..., gt=0)


class AgentQuoteLine(BaseModel):
    product_id: UUID
    sku: str
    name: str
    quantity: int
    unit_price_paise: int
    line_total_paise: int


class AgentQuoteRead(BaseModel):
    quote_id: str
    currency: Literal["INR"] = "INR"
    amount_paise: int
    max_amount_paise: int
    within_delegated_limit: bool
    executable: bool
    lines: list[AgentQuoteLine]
    explanation: str
    blocked_reasons: list[str] = Field(default_factory=list)


class AgentExecuteRequest(AgentQuoteRequest):
    quote_id: str = Field(..., min_length=16)
    buyer_authorized: bool
    buyer_reference: str | None = Field(default=None, max_length=120)


class AgentExecuteRead(BaseModel):
    success: bool
    session_id: UUID
    cart_id: UUID
    cart_version: int
    approval_id: UUID
    local_order_id: UUID
    razorpay_order_id: str
    razorpay_key_id: str
    amount_paise: int
    currency: str
    status: str
    audit_path: str
    explanation: str