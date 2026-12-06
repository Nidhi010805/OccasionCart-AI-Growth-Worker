from __future__ import annotations

from sqlalchemy.orm import Session

from app.ai.catalog_tools import (
    get_product_candidate_payload,
    search_catalog_products,
)
from app.ai.schemas import (
    CategoryBudget,
    CompleteLookPlan,
    PlannedProduct,
    ShoppingIntent,
)


# ---------------------------------------------------------------------------
# Planning configuration
# ---------------------------------------------------------------------------

RECOMMENDATIONS_PER_CATEGORY = 8

DEFAULT_CATEGORY_SHARES = {
    "OUTFIT": 0.45,
    "JEWELLERY": 0.20,
    "FOOTWEAR": 0.15,
    "MAKEUP": 0.08,
    "CLUTCH": 0.07,
    "ACCESSORY": 0.05,
}

PAIRING_CATEGORIES = (
    "JEWELLERY",
    "FOOTWEAR",
    "MAKEUP",
    "CLUTCH",
)

CROSS_SELL_CATEGORIES = (
    "JEWELLERY",
    "FOOTWEAR",
    "CLUTCH",
    "ACCESSORY",
    "MAKEUP",
)

PRODUCT_TYPE_CATEGORY_MAP = {
    # Outfit
    "saree": "OUTFIT",
    "sari": "OUTFIT",
    "sarees": "OUTFIT",
    "saris": "OUTFIT",
    "lehenga": "OUTFIT",
    "lehengas": "OUTFIT",
    "gown": "OUTFIT",
    "gowns": "OUTFIT",
    "dress": "OUTFIT",
    "dresses": "OUTFIT",
    "anarkali": "OUTFIT",
    "kurta": "OUTFIT",
    "kurti": "OUTFIT",
    "sharara": "OUTFIT",
    "coord": "OUTFIT",
    "co-ord": "OUTFIT",

    # Jewellery
    "earring": "JEWELLERY",
    "earrings": "JEWELLERY",
    "jhumka": "JEWELLERY",
    "jhumkas": "JEWELLERY",
    "necklace": "JEWELLERY",
    "choker": "JEWELLERY",
    "bangle": "JEWELLERY",
    "bangles": "JEWELLERY",
    "bracelet": "JEWELLERY",
    "ring": "JEWELLERY",
    "pendant": "JEWELLERY",
    "tikka": "JEWELLERY",
    "stud": "JEWELLERY",
    "studs": "JEWELLERY",

    # Footwear
    "heel": "FOOTWEAR",
    "heels": "FOOTWEAR",
    "sandal": "FOOTWEAR",
    "sandals": "FOOTWEAR",
    "flat": "FOOTWEAR",
    "flats": "FOOTWEAR",
    "pump": "FOOTWEAR",
    "pumps": "FOOTWEAR",
    "jutti": "FOOTWEAR",
    "juttis": "FOOTWEAR",
    "mojari": "FOOTWEAR",
    "wedge": "FOOTWEAR",
    "wedges": "FOOTWEAR",

    # Makeup
    "lipstick": "MAKEUP",
    "blush": "MAKEUP",
    "foundation": "MAKEUP",
    "kajal": "MAKEUP",
    "eyeliner": "MAKEUP",
    "eyeshadow": "MAKEUP",
    "highlighter": "MAKEUP",
    "compact": "MAKEUP",
    "mascara": "MAKEUP",

    # Clutch
    "clutch": "CLUTCH",
    "potli": "CLUTCH",
    "bag": "CLUTCH",

    # Accessory
    "belt": "ACCESSORY",
    "scarf": "ACCESSORY",
    "stole": "ACCESSORY",
    "watch": "ACCESSORY",
    "brooch": "ACCESSORY",
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _category_value(category) -> str:
    if hasattr(category, "value"):
        return str(category.value)

    return str(category)


def _normalize_product_type(
    value: str,
) -> str:
    normalized = (
        value.strip()
        .lower()
        .replace("_", " ")
        .replace("-", " ")
    )

    normalized = " ".join(
        normalized.split()
    )

    aliases = {
        "sari": "saree",
        "saris": "saree",
        "sarees": "saree",

        "lehengas": "lehenga",
        "gowns": "gown",
        "dresses": "dress",

        "heel": "heels",

        "earring": "earrings",

        "jhumka": "jhumkas",

        "sandal": "sandals",

        "flat": "flats",

        "pump": "pumps",

        "jutti": "juttis",

        "wedge": "wedges",

        "co ord": "coord",
        "co ords": "coord",
        "coords": "coord",
    }

    return aliases.get(
        normalized,
        normalized,
    )


def _category_for_product_type(
    product_type: str,
) -> str | None:
    normalized = _normalize_product_type(
        product_type
    )

    return PRODUCT_TYPE_CATEGORY_MAP.get(
        normalized
    )


def _product_types_by_category(
    intent: ShoppingIntent,
) -> dict[str, list[str]]:
    output: dict[str, list[str]] = {}

    for product_type in (
        intent.requested_product_types
    ):
        normalized = _normalize_product_type(
            product_type
        )

        category = _category_for_product_type(
            normalized
        )

        if category is None:
            continue

        output.setdefault(
            category,
            [],
        )

        if normalized not in output[category]:
            output[category].append(
                normalized
            )

    return output


def _format_inr(
    paise: int,
) -> str:
    return f"₹{paise // 100:,}"


# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------

def _planning_categories(
    intent: ShoppingIntent,
) -> list[str]:
    """Build the categories shown in the recommendation experience.

    If the shopper wants to buy an outfit, we also prepare bounded pairing
    categories so the experience becomes:

        choose outfit -> choose jewellery -> footwear -> makeup -> clutch

    These are recommendation groups only. Nothing is added automatically.
    """

    categories: list[str] = []

    for category in (
        intent.requested_categories
    ):
        value = _category_value(
            category
        )

        if value not in categories:
            categories.append(
                value
            )

    product_types = (
        _product_types_by_category(
            intent
        )
    )

    for category in product_types:
        if category not in categories:
            categories.append(
                category
            )

    # If the user is shopping for an outfit, build the overall-look
    # recommendation experience too.
    if "OUTFIT" in categories:
        for category in PAIRING_CATEGORIES:
            if category not in categories:
                categories.append(
                    category
                )

    # If the user already owns an outfit, don't recommend another outfit
    # unless they explicitly requested one.
    if (
        intent.existing_outfit_type
        and "OUTFIT" not in categories
    ):
        for category in PAIRING_CATEGORIES:
            if category not in categories:
                categories.append(
                    category
                )

    if not categories:
        categories = [
            "JEWELLERY",
            "FOOTWEAR",
            "CLUTCH",
        ]

    return categories


# ---------------------------------------------------------------------------
# Budget allocation
# ---------------------------------------------------------------------------

def allocate_category_budgets(
    intent: ShoppingIntent,
) -> dict[str, int]:
    budget = intent.budget_paise

    if budget is None:
        raise ValueError(
            "Budget is required for look planning."
        )

    categories = _planning_categories(
        intent
    )

    weights: dict[str, float] = {}

    for category in categories:
        weights[category] = (
            DEFAULT_CATEGORY_SHARES.get(
                category,
                0.10,
            )
        )

    priority_categories = {
        _category_value(category)
        for category in (
            intent.priority_categories
        )
    }

    low_priority_categories = {
        _category_value(category)
        for category in (
            intent.low_priority_categories
        )
    }

    for category in categories:
        if category in priority_categories:
            weights[category] *= 1.50

        if category in low_priority_categories:
            weights[category] *= 0.60

    total_weight = sum(
        weights.values()
    )

    if total_weight <= 0:
        equal_share = (
            budget // len(categories)
        )

        allocations = {
            category: equal_share
            for category in categories
        }

        # Put integer remainder in the first category.
        remainder = (
            budget
            - sum(allocations.values())
        )

        if categories:
            allocations[
                categories[0]
            ] += remainder

        return allocations

    allocations: dict[str, int] = {}

    running_total = 0

    for index, category in enumerate(
        categories
    ):
        if index == len(categories) - 1:
            allocation = (
                budget - running_total
            )
        else:
            allocation = int(
                budget
                * (
                    weights[category]
                    / total_weight
                )
            )

        allocation = max(
            allocation,
            0,
        )

        allocations[category] = (
            allocation
        )

        running_total += allocation

    return allocations


# ---------------------------------------------------------------------------
# Ranking
# ---------------------------------------------------------------------------

def _product_matches_type(
    product,
    product_type: str,
) -> bool:
    normalized = _normalize_product_type(
        product_type
    )

    text_parts = [
        product.name or "",
        product.description or "",
        product.material or "",
    ]

    text_parts.extend(
        str(tag)
        for tag in (
            product.style_tags
            or []
        )
    )

    searchable = (
        " ".join(text_parts)
        .lower()
        .replace("_", " ")
        .replace("-", " ")
    )

    aliases = {
        "saree": {
            "saree",
            "sari",
        },
        "lehenga": {
            "lehenga",
        },
        "gown": {
            "gown",
        },
        "dress": {
            "dress",
            "maxi",
        },
        "heels": {
            "heel",
            "heels",
        },
        "earrings": {
            "earring",
            "earrings",
            "stud",
            "studs",
            "jhumka",
            "jhumkas",
        },
        "jhumkas": {
            "jhumka",
            "jhumkas",
        },
        "necklace": {
            "necklace",
        },
        "sandals": {
            "sandal",
            "sandals",
        },
        "flats": {
            "flat",
            "flats",
        },
        "juttis": {
            "jutti",
            "juttis",
            "mojari",
        },
        "lipstick": {
            "lipstick",
        },
        "clutch": {
            "clutch",
            "potli",
        },
    }

    terms = aliases.get(
        normalized,
        {
            normalized,
        },
    )

    return any(
        term in searchable
        for term in terms
    )


def _product_score(
    product,
    *,
    intent: ShoppingIntent,
    requested_product_types: list[str],
) -> tuple[int, int, int, str]:
    score = 0

    product_styles = {
        str(style).strip().lower()
        for style in (
            product.style_tags
            or []
        )
    }

    product_occasions = {
        str(occasion).strip().lower()
        for occasion in (
            product.occasion_tags
            or []
        )
    }

    preferred_styles = {
        style.strip().lower()
        for style in (
            intent.style_preferences
        )
        if style.strip()
    }

    if requested_product_types:
        if any(
            _product_matches_type(
                product,
                product_type,
            )
            for product_type
            in requested_product_types
        ):
            score += 100

    style_overlap = (
        product_styles
        & preferred_styles
    )

    score += (
        len(style_overlap) * 15
    )

    if (
        intent.occasion
        and intent.occasion.lower()
        in product_occasions
    ):
        score += 25

    # If the shopper already owns an outfit, matching color is a useful
    # deterministic signal for pairing recommendations.
    if (
        intent.existing_outfit_color
        and product.primary_color
        and (
            intent.existing_outfit_color.lower()
            == product.primary_color.lower()
        )
    ):
        score += 12

    return (
        score,
        1 if product.stock_quantity > 0 else 0,
        -product.price_paise,
        product.name.lower(),
    )


def _rank_candidates(
    products,
    *,
    intent: ShoppingIntent,
    requested_product_types: list[str],
):
    return sorted(
        products,
        key=lambda product: _product_score(
            product,
            intent=intent,
            requested_product_types=(
                requested_product_types
            ),
        ),
        reverse=True,
    )


# ---------------------------------------------------------------------------
# Product conversion + explainability
# ---------------------------------------------------------------------------

def _planned_product_from_product(
    product,
    *,
    reason: str,
) -> PlannedProduct:
    payload = (
        get_product_candidate_payload(
            product
        )
    )

    return PlannedProduct(
        product_id=payload[
            "product_id"
        ],
        sku=payload["sku"],
        name=payload["name"],
        category=payload[
            "category"
        ],
        price_paise=payload[
            "price_paise"
        ],
        quantity=1,
        primary_color=payload[
            "primary_color"
        ],
        image_url=payload[
            "image_url"
        ],
        reason=reason,
    )


def build_recommendation_reason(
    *,
    product,
    category: str,
    intent: ShoppingIntent,
    category_budget_paise: int,
    requested_product_types: list[str] | None = None,
) -> str:
    normalized_category = (
        category.lower()
    )

    requested_product_types = (
        requested_product_types
        or []
    )

    priority_categories = {
        _category_value(item)
        for item in (
            intent.priority_categories
        )
    }

    product_styles = {
        str(style).strip().lower()
        for style in (
            product.style_tags
            or []
        )
    }

    product_occasions = {
        str(occasion).strip().lower()
        for occasion in (
            product.occasion_tags
            or []
        )
    }

    preferred_styles = {
        style.strip().lower()
        for style in (
            intent.style_preferences
        )
        if style.strip()
    }

    # 1. Explicit product type is the strongest shopper-facing reason.
    for product_type in (
        requested_product_types
    ):
        if _product_matches_type(
            product,
            product_type,
        ):
            return (
                f"Matches your {product_type} request and stays "
                f"within the {_format_inr(category_budget_paise)} "
                f"{normalized_category} allocation."
            )

    # 2. Priority category.
    if category in priority_categories:
        return (
            f"Fits your priority for {normalized_category} while "
            f"staying within its "
            f"{_format_inr(category_budget_paise)} allocation."
        )

    # 3. Style match.
    matched_styles = (
        preferred_styles
        & product_styles
    )

    if matched_styles:
        style = sorted(
            matched_styles
        )[0]

        return (
            f"Matches your {style} style for the "
            f"{intent.occasion or 'occasion'} look."
        )

    # 4. Occasion match.
    if (
        intent.occasion
        and intent.occasion.lower()
        in product_occasions
    ):
        return (
            f"Tagged for your {intent.occasion} occasion and "
            f"priced within the planned "
            f"{_format_inr(category_budget_paise)} allocation."
        )

    # 5. Existing outfit color.
    if (
        intent.existing_outfit_color
        and product.primary_color
        and (
            intent.existing_outfit_color.lower()
            == product.primary_color.lower()
        )
    ):
        outfit = (
            intent.existing_outfit_type
            or "outfit"
        )

        return (
            f"Coordinates with your "
            f"{intent.existing_outfit_color} {outfit} "
            f"and fits the category budget."
        )

    # 6. Safe generic reason based on real budget/catalog facts.
    return (
        f"Available from the active catalog within the planned "
        f"{_format_inr(category_budget_paise)} "
        f"{normalized_category} allocation."
    )


# ---------------------------------------------------------------------------
# Existing bounded optional cross-sell support
# ---------------------------------------------------------------------------

def build_cross_sell_reason(
    *,
    product,
    intent: ShoppingIntent,
    remaining_paise: int,
) -> str:
    category = _category_value(
        product.category
    )

    return (
        f"Adds a {category.lower()} accent to your "
        f"{intent.occasion or 'look'} while staying within your "
        f"{_format_inr(remaining_paise)} remaining budget."
    )


def build_cross_sell_suggestions(
    db: Session,
    *,
    intent: ShoppingIntent,
    selected_products: list,
    current_total_paise: int,
    limit: int = 3,
) -> list[PlannedProduct]:
    """Preserve the existing explicit optional cross-sell helper.

    This should be used only after products are actually selected. Initial
    browse recommendations are not treated as accepted cross-sells.
    """

    if intent.budget_paise is None:
        return []

    remaining_paise = (
        intent.budget_paise
        - current_total_paise
    )

    if remaining_paise <= 0:
        return []

    selected_ids = {
        product.id
        for product in selected_products
    }

    selected_categories = {
        _category_value(
            product.category
        )
        for product in selected_products
    }

    suggestions: list[
        PlannedProduct
    ] = []

    offered_ids = set(
        selected_ids
    )

    for category in (
        CROSS_SELL_CATEGORIES
    ):
        if category in selected_categories:
            continue

        candidates = (
            search_catalog_products(
                db,
                category=category,
                max_price_paise=(
                    remaining_paise
                ),
                occasion=intent.occasion,
                styles=(
                    intent.style_preferences
                ),
                limit=5,
            )
        )

        candidate = next(
            (
                product
                for product in candidates
                if product.id
                not in offered_ids
            ),
            None,
        )

        if candidate is None:
            continue

        suggestions.append(
            _planned_product_from_product(
                candidate,
                reason=(
                    build_cross_sell_reason(
                        product=candidate,
                        intent=intent,
                        remaining_paise=(
                            remaining_paise
                        ),
                    )
                ),
            )
        )

        offered_ids.add(
            candidate.id
        )

        if (
            len(suggestions)
            >= limit
        ):
            break

    return suggestions


# ---------------------------------------------------------------------------
# Main look planner
# ---------------------------------------------------------------------------

def build_complete_look(
    db: Session,
    intent: ShoppingIntent,
) -> CompleteLookPlan:
    """Build recommendation choices without auto-selecting products."""

    if intent.budget_paise is None:
        raise ValueError(
            "Budget is required to build a complete look."
        )

    allocations = (
        allocate_category_budgets(
            intent
        )
    )

    product_types = (
        _product_types_by_category(
            intent
        )
    )

    recommendations: list[
        PlannedProduct
    ] = []

    category_budgets: list[
        CategoryBudget
    ] = []

    for category, allocation in (
        allocations.items()
    ):
        requested_types = (
            product_types.get(
                category,
                [],
            )
        )

        # For an explicit subtype such as saree or heels, pass it through
        # to the smarter product search service.
        search_query = None

        if requested_types:
            search_query = (
                " ".join(
                    requested_types
                )
            )

        candidates = (
            search_catalog_products(
                db,
                category=category,
                max_price_paise=(
                    allocation
                ),
                occasion=(
                    intent.occasion
                ),
                styles=(
                    intent.style_preferences
                ),
                query=search_query,
                limit=max(
                    RECOMMENDATIONS_PER_CATEGORY
                    * 2,
                    16,
                ),
            )
        )

        # If a subtype was explicitly requested, never pad the shopper's
        # options with unrelated product types.
        if requested_types:
            subtype_matches = [
                product
                for product in candidates
                if any(
                    _product_matches_type(
                        product,
                        product_type,
                    )
                    for product_type
                    in requested_types
                )
            ]

            if subtype_matches:
                candidates = (
                    subtype_matches
                )

        ranked_candidates = (
            _rank_candidates(
                candidates,
                intent=intent,
                requested_product_types=(
                    requested_types
                ),
            )
        )

        for product in (
            ranked_candidates[
                :RECOMMENDATIONS_PER_CATEGORY
            ]
        ):
            recommendations.append(
                _planned_product_from_product(
                    product,
                    reason=(
                        build_recommendation_reason(
                            product=product,
                            category=category,
                            intent=intent,
                            category_budget_paise=(
                                allocation
                            ),
                            requested_product_types=(
                                requested_types
                            ),
                        )
                    ),
                )
            )

        category_budgets.append(
            CategoryBudget(
                category=category,
                allocated_budget_paise=(
                    allocation
                ),
            )
        )

    # ------------------------------------------------------------------
    # Critical consent boundary
    # ------------------------------------------------------------------
    #
    # Nothing has been selected by the shopper yet.
    #
    # Therefore:
    # - products = []
    # - cart starts empty
    # - total = 0
    # - entire budget remains available
    #
    # Recommendation is not consent.
    # ------------------------------------------------------------------

    return CompleteLookPlan(
        products=[],
        recommendations=(
            recommendations
        ),
        alternatives=[],
        cross_sell_suggestions=[],
        category_budgets=(
            category_budgets
        ),
        total_paise=0,
        budget_paise=(
            intent.budget_paise
        ),
        remaining_paise=(
            intent.budget_paise
        ),
        within_budget=True,
        explanation=(
            "We curated real catalog options for your "
            f"{intent.occasion or 'occasion'} within your "
            f"{_format_inr(intent.budget_paise)} budget. "
            "Nothing has been added automatically — choose the pieces "
            "you want, then review and explicitly approve the final cart."
        ),
    )