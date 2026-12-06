"""Catalog tools used by the OccasionCart AI workflow.

The AI is never allowed to invent products. Every recommendation returned
from this module originates from a real Product row in the merchant catalog.

This module converts catalog rows into bounded, shopper-facing recommendation
options that can later be selected by the human shopper.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.ai.schemas import ProductRecommendation
from app.models.product import Product, ProductCategory
from app.services.product_service import search_products


# Maximum number of choices shown for one recommendation group.
MAX_OPTIONS_PER_GROUP = 8


# ---------------------------------------------------------------------------
# Product type -> category mapping
# ---------------------------------------------------------------------------

PRODUCT_TYPE_CATEGORY_MAP: dict[str, ProductCategory] = {
    # Outfit
    "saree": ProductCategory.OUTFIT,
    "sari": ProductCategory.OUTFIT,
    "lehenga": ProductCategory.OUTFIT,
    "gown": ProductCategory.OUTFIT,
    "dress": ProductCategory.OUTFIT,
    "anarkali": ProductCategory.OUTFIT,
    "kurta": ProductCategory.OUTFIT,
    "kurti": ProductCategory.OUTFIT,
    "sharara": ProductCategory.OUTFIT,
    "palazzo": ProductCategory.OUTFIT,
    "coord": ProductCategory.OUTFIT,
    "co-ord": ProductCategory.OUTFIT,
    "indo western": ProductCategory.OUTFIT,
    "indo-western": ProductCategory.OUTFIT,

    # Jewellery
    "earring": ProductCategory.JEWELLERY,
    "earrings": ProductCategory.JEWELLERY,
    "jhumka": ProductCategory.JEWELLERY,
    "jhumkas": ProductCategory.JEWELLERY,
    "necklace": ProductCategory.JEWELLERY,
    "choker": ProductCategory.JEWELLERY,
    "bangle": ProductCategory.JEWELLERY,
    "bangles": ProductCategory.JEWELLERY,
    "bracelet": ProductCategory.JEWELLERY,
    "ring": ProductCategory.JEWELLERY,
    "pendant": ProductCategory.JEWELLERY,
    "maang tikka": ProductCategory.JEWELLERY,
    "tikka": ProductCategory.JEWELLERY,
    "stud": ProductCategory.JEWELLERY,
    "studs": ProductCategory.JEWELLERY,

    # Footwear
    "heel": ProductCategory.FOOTWEAR,
    "heels": ProductCategory.FOOTWEAR,
    "sandals": ProductCategory.FOOTWEAR,
    "sandal": ProductCategory.FOOTWEAR,
    "flats": ProductCategory.FOOTWEAR,
    "flat": ProductCategory.FOOTWEAR,
    "pumps": ProductCategory.FOOTWEAR,
    "pump": ProductCategory.FOOTWEAR,
    "jutti": ProductCategory.FOOTWEAR,
    "juttis": ProductCategory.FOOTWEAR,
    "mojari": ProductCategory.FOOTWEAR,
    "wedges": ProductCategory.FOOTWEAR,
    "wedge": ProductCategory.FOOTWEAR,

    # Makeup
    "lipstick": ProductCategory.MAKEUP,
    "blush": ProductCategory.MAKEUP,
    "foundation": ProductCategory.MAKEUP,
    "kajal": ProductCategory.MAKEUP,
    "eyeliner": ProductCategory.MAKEUP,
    "eyeshadow": ProductCategory.MAKEUP,
    "highlighter": ProductCategory.MAKEUP,
    "compact": ProductCategory.MAKEUP,
    "mascara": ProductCategory.MAKEUP,
    "setting spray": ProductCategory.MAKEUP,

    # Clutch
    "clutch": ProductCategory.CLUTCH,
    "potli": ProductCategory.CLUTCH,
    "evening bag": ProductCategory.CLUTCH,

    # Accessory
    "belt": ProductCategory.ACCESSORY,
    "scarf": ProductCategory.ACCESSORY,
    "stole": ProductCategory.ACCESSORY,
    "watch": ProductCategory.ACCESSORY,
    "brooch": ProductCategory.ACCESSORY,
    "sunglasses": ProductCategory.ACCESSORY,
    "hair accessory": ProductCategory.ACCESSORY,
    "hair pins": ProductCategory.ACCESSORY,
}


# ---------------------------------------------------------------------------
# Public catalog recommendation function
# ---------------------------------------------------------------------------

def get_catalog_recommendations(
    db: Session,
    *,
    category: ProductCategory,
    product_type: str | None = None,
    occasion: str | None = None,
    preferred_colors: list[str] | None = None,
    preferred_styles: list[str] | None = None,
    min_price_paise: int | None = None,
    max_price_paise: int | None = None,
    limit: int = MAX_OPTIONS_PER_GROUP,
    exclude_product_ids: set[UUID] | None = None,
    selected_product: Product | None = None,
) -> list[ProductRecommendation]:
    """Return bounded recommendations from the real merchant catalog.

    The function intentionally separates recommendation from cart mutation.

    Calling this function:
    - does NOT create a cart item
    - does NOT reserve stock
    - does NOT approve anything
    - does NOT create a payment

    It only returns real catalog choices for the shopper.

    `selected_product` may be supplied when recommending a pairing around an
    item the shopper already selected. Pairing is deterministic and based on
    catalog attributes such as color, occasion, style, and budget.
    """

    safe_limit = max(
        1,
        min(
            limit,
            MAX_OPTIONS_PER_GROUP,
        ),
    )

    excluded = (
        exclude_product_ids
        or set()
    )

    normalized_product_type = (
        _normalize_product_type(
            product_type
        )
        if product_type
        else None
    )

    colors = [
        value.strip().lower()
        for value in (
            preferred_colors
            or []
        )
        if value and value.strip()
    ]

    styles = [
        value.strip().lower()
        for value in (
            preferred_styles
            or []
        )
        if value and value.strip()
    ]

    # Build a short natural-language search query. product_service handles
    # subtype aliases and relevance ranking.
    query_parts: list[str] = []

    if normalized_product_type:
        query_parts.append(
            normalized_product_type
        )

    if colors:
        query_parts.append(
            colors[0]
        )

    if occasion:
        query_parts.append(
            occasion
        )

    if styles:
        query_parts.append(
            styles[0]
        )

    search_query = (
        " ".join(query_parts)
        if query_parts
        else None
    )

    # Fetch more than we display so pairing/re-ranking has room to work.
    candidate_limit = max(
        30,
        safe_limit * 4,
    )

    candidates, _ = search_products(
        db=db,
        category=category,
        min_price_paise=min_price_paise,
        max_price_paise=max_price_paise,
        in_stock=True,
        is_active=True,
        query=search_query,
        limit=candidate_limit,
        offset=0,
    )

    filtered = [
        product
        for product in candidates
        if product.id not in excluded
    ]

    # If natural-language search was too narrow, safely fall back to the
    # category while preserving hard commerce constraints.
    if len(filtered) < safe_limit:
        fallback, _ = search_products(
            db=db,
            category=category,
            min_price_paise=min_price_paise,
            max_price_paise=max_price_paise,
            in_stock=True,
            is_active=True,
            limit=max(
                50,
                safe_limit * 6,
            ),
            offset=0,
        )

        existing_ids = {
            product.id
            for product in filtered
        }

        for product in fallback:
            if product.id in excluded:
                continue

            if product.id in existing_ids:
                continue

            # If the shopper explicitly requested a subtype such as saree,
            # do not fill remaining slots with unrelated outfits such as
            # gowns or lehengas.
            if (
                normalized_product_type
                and not _matches_product_type(
                    product,
                    normalized_product_type,
                )
            ):
                continue

            filtered.append(
                product
            )
            existing_ids.add(
                product.id
            )

    ranked = sorted(
        filtered,
        key=lambda product: (
            -_pairing_score(
                product,
                selected_product=selected_product,
                occasion=occasion,
                preferred_colors=colors,
                preferred_styles=styles,
                requested_product_type=normalized_product_type,
            ),
            product.price_paise,
            product.name.lower(),
            str(product.id),
        ),
    )

    recommendations: list[
        ProductRecommendation
    ] = []

    for product in ranked[
        :safe_limit
    ]:
        recommendations.append(
            _to_recommendation(
                product,
                selected_product=selected_product,
                occasion=occasion,
                requested_product_type=normalized_product_type,
                preferred_colors=colors,
                preferred_styles=styles,
                max_price_paise=max_price_paise,
            )
        )

    return recommendations


# ---------------------------------------------------------------------------
# Pairing / relevance
# ---------------------------------------------------------------------------

def _pairing_score(
    product: Product,
    *,
    selected_product: Product | None,
    occasion: str | None,
    preferred_colors: list[str],
    preferred_styles: list[str],
    requested_product_type: str | None,
) -> int:
    score = 0

    if (
        requested_product_type
        and _matches_product_type(
            product,
            requested_product_type,
        )
    ):
        score += 100

    product_color = (
        product.primary_color
        or ""
    ).lower()

    product_styles = {
        str(value).lower()
        for value in (
            product.style_tags
            or []
        )
    }

    product_occasions = {
        str(value).lower()
        for value in (
            product.occasion_tags
            or []
        )
    }

    if preferred_colors:
        if product_color in preferred_colors:
            score += 35

    if preferred_styles:
        overlap = (
            product_styles
            & set(preferred_styles)
        )

        score += (
            len(overlap) * 18
        )

    if (
        occasion
        and occasion.lower()
        in product_occasions
    ):
        score += 30

    if selected_product is not None:
        score += _selected_item_pairing_score(
            selected_product,
            product,
        )

    if product.stock_quantity > 0:
        score += 5

    if product.is_active:
        score += 3

    return score


def _selected_item_pairing_score(
    selected: Product,
    candidate: Product,
) -> int:
    """Score a candidate around a shopper-selected anchor item.

    This is intentionally a small deterministic fashion heuristic rather
    than an unsupported "AI confidence score".
    """

    score = 0

    selected_color = (
        selected.primary_color
        or ""
    ).lower()

    candidate_color = (
        candidate.primary_color
        or ""
    ).lower()

    selected_styles = {
        str(value).lower()
        for value in (
            selected.style_tags
            or []
        )
    }

    candidate_styles = {
        str(value).lower()
        for value in (
            candidate.style_tags
            or []
        )
    }

    selected_occasions = {
        str(value).lower()
        for value in (
            selected.occasion_tags
            or []
        )
    }

    candidate_occasions = {
        str(value).lower()
        for value in (
            candidate.occasion_tags
            or []
        )
    }

    # Shared occasion context.
    score += (
        len(
            selected_occasions
            & candidate_occasions
        )
        * 12
    )

    # Shared style context.
    score += (
        len(
            selected_styles
            & candidate_styles
        )
        * 8
    )

    # Deterministic color compatibility.
    compatible_colors = (
        _compatible_colors(
            selected_color
        )
    )

    if (
        candidate_color
        in compatible_colors
    ):
        score += 30

    if (
        candidate_color
        == selected_color
        and selected_color
    ):
        score += 12

    return score


def _compatible_colors(
    color: str,
) -> set[str]:
    """Return a small deterministic pairing palette."""

    palettes: dict[
        str,
        set[str],
    ] = {
        "black": {
            "black",
            "gold",
            "silver",
            "rose_gold",
            "nude",
            "beige",
            "champagne",
            "red",
            "wine",
        },
        "white": {
            "white",
            "silver",
            "gold",
            "rose_gold",
            "black",
            "nude",
            "beige",
            "pearl",
        },
        "ivory": {
            "ivory",
            "gold",
            "pearl",
            "champagne",
            "beige",
            "nude",
            "rose_gold",
        },
        "beige": {
            "beige",
            "nude",
            "gold",
            "brown",
            "champagne",
            "black",
        },
        "nude": {
            "nude",
            "beige",
            "gold",
            "rose_gold",
            "brown",
            "black",
        },
        "maroon": {
            "maroon",
            "gold",
            "champagne",
            "beige",
            "nude",
            "pearl",
        },
        "wine": {
            "wine",
            "gold",
            "rose_gold",
            "champagne",
            "black",
            "nude",
        },
        "red": {
            "red",
            "gold",
            "black",
            "nude",
            "champagne",
        },
        "pink": {
            "pink",
            "rose_gold",
            "silver",
            "pearl",
            "white",
            "nude",
        },
        "blush": {
            "blush",
            "rose_gold",
            "pearl",
            "champagne",
            "nude",
            "ivory",
        },
        "lavender": {
            "lavender",
            "silver",
            "pearl",
            "white",
            "nude",
            "rose_gold",
        },
        "purple": {
            "purple",
            "silver",
            "gold",
            "black",
            "nude",
        },
        "emerald": {
            "emerald",
            "gold",
            "champagne",
            "black",
            "nude",
        },
        "green": {
            "green",
            "gold",
            "beige",
            "nude",
            "brown",
        },
        "navy": {
            "navy",
            "silver",
            "gold",
            "nude",
            "beige",
            "white",
        },
        "blue": {
            "blue",
            "silver",
            "white",
            "nude",
            "beige",
        },
        "brown": {
            "brown",
            "gold",
            "beige",
            "nude",
            "ivory",
        },
        "gold": {
            "gold",
            "maroon",
            "black",
            "ivory",
            "emerald",
            "champagne",
        },
        "silver": {
            "silver",
            "black",
            "white",
            "navy",
            "lavender",
            "blue",
        },
    }

    return palettes.get(
        color,
        {
            color,
            "gold",
            "silver",
            "nude",
            "beige",
            "black",
        },
    )


# ---------------------------------------------------------------------------
# Grounded shopper-facing reason
# ---------------------------------------------------------------------------

def _to_recommendation(
    product: Product,
    *,
    selected_product: Product | None,
    occasion: str | None,
    requested_product_type: str | None,
    preferred_colors: list[str],
    preferred_styles: list[str],
    max_price_paise: int | None,
) -> ProductRecommendation:
    return ProductRecommendation(
        product_id=product.id,
        sku=product.sku,
        name=product.name,
        category=product.category,
        price_paise=product.price_paise,
        currency=product.currency,
        primary_color=(
            product.primary_color
        ),
        secondary_colors=list(
            product.secondary_colors
            or []
        ),
        style_tags=list(
            product.style_tags
            or []
        ),
        occasion_tags=list(
            product.occasion_tags
            or []
        ),
        material=product.material,
        image_url=product.image_url,
        stock_quantity=max(
            0,
            product.stock_quantity,
        ),
        reason=_build_reason(
            product,
            selected_product=selected_product,
            occasion=occasion,
            requested_product_type=requested_product_type,
            preferred_colors=preferred_colors,
            preferred_styles=preferred_styles,
            max_price_paise=max_price_paise,
        ),
    )


def _build_reason(
    product: Product,
    *,
    selected_product: Product | None,
    occasion: str | None,
    requested_product_type: str | None,
    preferred_colors: list[str],
    preferred_styles: list[str],
    max_price_paise: int | None,
) -> str:
    """Create a short explanation using only known catalog facts."""

    reasons: list[str] = []

    product_color = (
        product.primary_color
        or ""
    ).lower()

    product_styles = {
        str(value).lower()
        for value in (
            product.style_tags
            or []
        )
    }

    product_occasions = {
        str(value).lower()
        for value in (
            product.occasion_tags
            or []
        )
    }

    if (
        requested_product_type
        and _matches_product_type(
            product,
            requested_product_type,
        )
    ):
        reasons.append(
            f"Matches your {requested_product_type} request"
        )

    if (
        occasion
        and occasion.lower()
        in product_occasions
    ):
        reasons.append(
            f"Tagged for {occasion.replace('_', ' ')}"
        )

    if (
        preferred_colors
        and product_color
        in preferred_colors
    ):
        reasons.append(
            f"Matches your {product_color.replace('_', ' ')} color preference"
        )

    style_overlap = (
        product_styles
        & set(preferred_styles)
    )

    if style_overlap:
        style = sorted(
            style_overlap
        )[0]

        reasons.append(
            f"Fits your {style.replace('_', ' ')} style"
        )

    if selected_product is not None:
        selected_color = (
            selected_product.primary_color
            or ""
        ).lower()

        if (
            product_color
            in _compatible_colors(
                selected_color
            )
        ):
            reasons.append(
                "Color-pairs with your selected piece"
            )

        shared_occasion = (
            {
                str(value).lower()
                for value in (
                    selected_product.occasion_tags
                    or []
                )
            }
            & product_occasions
        )

        if shared_occasion:
            reasons.append(
                "Shares the occasion styling of your selected piece"
            )

    if (
        max_price_paise is not None
        and product.price_paise
        <= max_price_paise
    ):
        reasons.append(
            "Fits the current category budget"
        )

    if product.material:
        reasons.append(
            f"{product.material} finish"
        )

    if not reasons:
        reasons.append(
            "Available from the active merchant catalog"
        )

    # Keep the UI concise.
    return ". ".join(
        reasons[:2]
    ) + "."


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def infer_category_for_product_type(
    product_type: str,
) -> ProductCategory | None:
    """Map a shopper-facing product type to a merchant category."""

    normalized = (
        _normalize_product_type(
            product_type
        )
    )

    if normalized in (
        PRODUCT_TYPE_CATEGORY_MAP
    ):
        return (
            PRODUCT_TYPE_CATEGORY_MAP[
                normalized
            ]
        )

    # Basic plural fallback.
    if normalized.endswith("s"):
        singular = normalized[:-1]

        return (
            PRODUCT_TYPE_CATEGORY_MAP.get(
                singular
            )
        )

    return None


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
        "saris": "saree",
        "sari": "saree",
        "sarees": "saree",

        "lehengas": "lehenga",

        "gowns": "gown",

        "dresses": "dress",

        "heels": "heels",
        "heel": "heels",

        "earring": "earrings",
        "earrings": "earrings",

        "jhumka": "jhumkas",
        "jhumkas": "jhumkas",

        "sandals": "sandals",
        "sandal": "sandals",

        "juttis": "juttis",
        "jutti": "juttis",

        "wedges": "wedges",
        "wedge": "wedges",

        "co ord": "coord",
        "co ords": "coord",
        "coords": "coord",
    }

    return aliases.get(
        normalized,
        normalized,
    )


def _matches_product_type(
    product: Product,
    requested_type: str,
) -> bool:
    """Check product subtype using real catalog text/tags."""

    requested = (
        _normalize_product_type(
            requested_type
        )
    )

    searchable_parts = [
        product.name or "",
        product.description or "",
        product.material or "",
    ]

    searchable_parts.extend(
        str(value)
        for value in (
            product.style_tags
            or []
        )
    )

    text = (
        " ".join(
            searchable_parts
        )
        .lower()
        .replace("_", " ")
        .replace("-", " ")
    )

    alias_groups: dict[
        str,
        set[str],
    ] = {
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
        },
    }

    aliases = alias_groups.get(
        requested,
        {
            requested,
        },
    )

    return any(
        alias in text
        for alias in aliases
    )

def get_product_candidate_payload(
    product: Product,
) -> dict:
    """
    Convert a real Product row into the exact payload expected by look_planner.
    """
    return {
        "product_id": product.id,
        "sku": product.sku,
        "name": product.name,
        "category": (
            product.category.value
            if hasattr(product.category, "value")
            else str(product.category)
        ),
        "price_paise": product.price_paise,
        "currency": product.currency,
        "primary_color": product.primary_color,
        "secondary_colors": list(product.secondary_colors or []),
        "style_tags": list(product.style_tags or []),
        "occasion_tags": list(product.occasion_tags or []),
        "material": product.material,
        "image_url": product.image_url,
        "stock_quantity": max(0, product.stock_quantity),
    }


def search_catalog_products(
    db: Session,
    category: ProductCategory | str,
    max_price_paise: int | None = None,
    occasion: str | None = None,
    styles: list[str] | None = None,
    query: str | None = None,
    limit: int = 10,
) -> list[Product]:
    """
    Compatibility helper used by look_planner.

    Returns only real, active, in-stock merchant catalog Product rows.
    It never mutates the cart, reserves stock, approves a cart, or creates
    a payment.
    """
    if isinstance(category, str):
        normalized_category = category.strip().upper()
        try:
            category = ProductCategory(normalized_category)
        except ValueError:
            try:
                category = ProductCategory[normalized_category]
            except (KeyError, TypeError):
                return []

    safe_limit = max(1, min(limit, 50))
    candidate_limit = max(30, safe_limit * 4)

    candidates, _ = search_products(
        db=db,
        category=category,
        max_price_paise=max_price_paise,
        in_stock=True,
        is_active=True,
        query=query,
        limit=candidate_limit,
        offset=0,
    )

    normalized_occasion = (
        occasion.strip().lower()
        if occasion and occasion.strip()
        else None
    )
    normalized_styles = {
        style.strip().lower()
        for style in (styles or [])
        if style and style.strip()
    }

    def relevance_score(product: Product) -> int:
        score = 0

        product_occasions = {
            str(value).strip().lower()
            for value in (product.occasion_tags or [])
        }
        product_styles = {
            str(value).strip().lower()
            for value in (product.style_tags or [])
        }

        if (
            normalized_occasion
            and normalized_occasion in product_occasions
        ):
            score += 30

        if normalized_styles:
            score += len(normalized_styles & product_styles) * 15

        if product.stock_quantity > 0:
            score += 5

        if product.is_active:
            score += 3

        return score

    ranked = sorted(
        candidates,
        key=lambda product: (
            -relevance_score(product),
            product.price_paise,
            product.name.lower(),
            str(product.id),
        ),
    )

    return ranked[:safe_limit]

