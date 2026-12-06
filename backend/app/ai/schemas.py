from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    Field,
    field_validator,
)


EventTime = Literal[
    "morning",
    "afternoon",
    "evening",
    "night",
]


AllowedCategory = Literal[
    "JEWELLERY",
    "FOOTWEAR",
    "CLUTCH",
    "MAKEUP",
    "ACCESSORY",
    "OUTFIT",
]


RefinementAction = Literal[
    "UPGRADE_CATEGORY",
    "CHEAPER_CATEGORY",
    "REMOVE_CATEGORY",
    "REPLACE_CATEGORY",
    "NO_CHANGE",
]


# ============================================================
# SHOPPING INTENT
# ============================================================


class ShoppingIntent(BaseModel):
    occasion: str | None = Field(
        default=None,
        description=(
            "Shopping occasion such as wedding, party, "
            "farewell, date, or office event."
        ),
    )

    event_time: EventTime | None = Field(
        default=None,
        description=(
            "Time of the event if explicitly or "
            "reasonably stated."
        ),
    )

    budget_paise: int | None = Field(
        default=None,
        ge=1,
        description=(
            "Total shopping budget converted to "
            "integer INR paise."
        ),
    )

    style_preferences: list[str] = Field(
        default_factory=list,
        description=(
            "Normalized style preferences such as "
            "royal, elegant, minimal, traditional."
        ),
    )

    priority_categories: list[AllowedCategory] = Field(
        default_factory=list,
        description=(
            "Categories the user wants to prioritize "
            "or spend more on."
        ),
    )

    low_priority_categories: list[AllowedCategory] = Field(
        default_factory=list,
        description=(
            "Categories where the user prefers to "
            "save money or compromise."
        ),
    )

    existing_outfit_type: str | None = Field(
        default=None,
        description=(
            "Existing outfit type, e.g. lehenga, "
            "saree, dress."
        ),
    )

    existing_outfit_color: str | None = Field(
        default=None,
        description=(
            "Normalized color of the outfit "
            "the user already owns."
        ),
    )

    requested_categories: list[AllowedCategory] = Field(
        default_factory=list,
        description=(
            "Top-level merchant categories explicitly requested "
            "or clearly implied by the user."
        ),
    )

    requested_product_types: list[str] = Field(
        default_factory=list,
        description=(
            "Concrete product types the shopper wants to browse, "
            "such as saree, lehenga, heels, earrings, or lipstick."
        ),
    )

    user_constraints: list[str] = Field(
        default_factory=list,
        description=(
            "Other meaningful user requirements "
            "that should be preserved."
        ),
    )

    needs_clarification: bool = Field(
        default=False,
        description=(
            "True only when critical information "
            "is missing or ambiguous."
        ),
    )

    clarification_question: str | None = Field(
        default=None,
        description=(
            "One concise clarification question, "
            "only if truly necessary."
        ),
    )

    @field_validator(
        "style_preferences",
        "requested_product_types",
        "user_constraints",
    )
    @classmethod
    def normalize_strings(
        cls,
        values: list[str],
    ) -> list[str]:
        output: list[str] = []

        for value in values:
            cleaned = value.strip().lower()

            if cleaned and cleaned not in output:
                output.append(cleaned)

        return output


# ============================================================
# INTENT API
# ============================================================


class IntentParseRequest(BaseModel):
    prompt: str = Field(
        ...,
        min_length=3,
        max_length=3000,
    )


class IntentParseResponse(BaseModel):
    raw_prompt: str
    intent: ShoppingIntent


# ============================================================
# CATALOG RECOMMENDATION
# ============================================================


class ProductRecommendation(BaseModel):
    """
    One real merchant-catalog recommendation.

    This is recommendation data only.

    Creating this object does NOT:
    - add anything to cart
    - reserve stock
    - create approval
    - create payment
    """

    product_id: UUID

    sku: str
    name: str
    category: str

    price_paise: int
    currency: str = "INR"

    primary_color: str | None = None

    secondary_colors: list[str] = Field(
        default_factory=list,
    )

    style_tags: list[str] = Field(
        default_factory=list,
    )

    occasion_tags: list[str] = Field(
        default_factory=list,
    )

    material: str | None = None

    image_url: str | None = None

    stock_quantity: int = Field(
        default=0,
        ge=0,
    )

    reason: str


# ============================================================
# PLANNED PRODUCT
# ============================================================


class PlannedProduct(BaseModel):
    product_id: UUID

    sku: str
    name: str
    category: str

    price_paise: int

    quantity: int = Field(
        default=1,
        ge=1,
    )

    primary_color: str | None = None

    image_url: str | None = None

    reason: str


# ============================================================
# CATEGORY BUDGET
# ============================================================


class CategoryBudget(BaseModel):
    category: AllowedCategory

    allocated_budget_paise: int = Field(
        ge=0,
    )


# ============================================================
# COMPLETE LOOK PLAN
# ============================================================


class CompleteLookPlan(BaseModel):
    # Products already selected into the active look.
    #
    # For the new recommendation-first flow,
    # this initially remains empty.
    products: list[PlannedProduct] = Field(
        default_factory=list,
    )

    # Human-selectable recommendation board.
    recommendations: list[PlannedProduct] = Field(
        default_factory=list,
        description=(
            "Real merchant catalog choices shown to the shopper. "
            "Nothing becomes a cart item until explicitly selected."
        ),
    )

    # Existing compatibility field.
    alternatives: list[PlannedProduct] = Field(
        default_factory=list,
        description=(
            "Alternative real catalog products. "
            "Suggestions only; not automatically added to cart."
        ),
    )

    # Optional explicit-consent cross-sell.
    cross_sell_suggestions: list[PlannedProduct] = Field(
        default_factory=list,
        description=(
            "Optional complementary products that require "
            "explicit shopper selection."
        ),
    )

    category_budgets: list[CategoryBudget] = Field(
        default_factory=list,
    )

    total_paise: int = 0

    budget_paise: int

    remaining_paise: int

    within_budget: bool

    explanation: str


# ============================================================
# LOOK PLAN API
# ============================================================


class LookPlanRequest(BaseModel):
    prompt: str = Field(
        ...,
        min_length=3,
        max_length=3000,
    )


class LookPlanResponse(BaseModel):
    raw_prompt: str

    intent: ShoppingIntent

    plan: CompleteLookPlan


# ============================================================
# REFINEMENT
# ============================================================


class RefinementIntent(BaseModel):
    action: RefinementAction

    category: AllowedCategory | None = None

    desired_styles: list[str] = Field(
        default_factory=list,
    )

    reason: str | None = None


# ============================================================
# AGENT CART
# ============================================================


class AgentCartItemRead(BaseModel):
    product_id: UUID

    sku: str
    name: str
    category: str

    quantity: int

    unit_price_paise: int

    line_total_paise: int

    primary_color: str | None = None

    image_url: str | None = None


class AgentCartRead(BaseModel):
    session_id: UUID

    cart_id: UUID

    cart_version: int

    total_paise: int

    budget_paise: int

    remaining_paise: int

    within_budget: bool

    items: list[AgentCartItemRead] = Field(
        default_factory=list,
    )


# ============================================================
# BUILD CART API
# ============================================================


class AgentBuildCartRequest(BaseModel):
    prompt: str = Field(
        ...,
        min_length=3,
        max_length=3000,
    )


class AgentBuildCartResponse(BaseModel):
    raw_prompt: str

    intent: ShoppingIntent

    plan: CompleteLookPlan

    cart: AgentCartRead

    message: str


# ============================================================
# REFINE CART API
# ============================================================


class AgentRefineRequest(BaseModel):
    session_id: UUID

    message: str = Field(
        ...,
        min_length=3,
        max_length=1500,
    )


class AgentRefineResponse(BaseModel):
    refinement: RefinementIntent

    cart: AgentCartRead

    approval_required: bool

    message: str


# ============================================================
# FULL AGENT RUN API
# ============================================================


class AgentRunRequest(BaseModel):
    prompt: str = Field(
        ...,
        min_length=3,
        max_length=3000,
    )

    create_cart: bool = True


class AgentRunResponse(BaseModel):
    stage: str

    raw_prompt: str

    intent: ShoppingIntent

    plan: CompleteLookPlan | None = None

    cart: AgentCartRead | None = None

    message: str