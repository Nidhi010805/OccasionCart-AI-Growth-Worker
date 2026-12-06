"""Product catalog business logic.

Routers stay thin and call into this module.

This module is also the catalog boundary used by AI shopping tools.
Recommendations are always backed by real Product rows — this service never
creates or invents products.

The search layer supports:
- category filters
- budget filters
- color filters
- occasion filters
- style/subtype filters
- material filters
- stock / active filters
- natural-language catalog queries
- requested option counts such as "show me 5 sarees"
- deterministic relevance ranking
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import Text, func, or_, select
from sqlalchemy.orm import Session

from app.models.product import Product, ProductCategory


# ---------------------------------------------------------------------------
# Search vocabulary
# ---------------------------------------------------------------------------

CATEGORY_KEYWORDS: dict[ProductCategory, set[str]] = {
    ProductCategory.OUTFIT: {
        "outfit",
        "outfits",
        "clothes",
        "clothing",
        "wear",
        "saree",
        "sarees",
        "sari",
        "saris",
        "lehenga",
        "lehengas",
        "gown",
        "gowns",
        "dress",
        "dresses",
        "kurta",
        "kurtas",
        "kurti",
        "kurtis",
        "anarkali",
        "anarkalis",
        "sharara",
        "shararas",
        "palazzo",
        "palazzos",
        "coord",
        "coords",
        "co-ord",
        "co-ords",
        "indo-western",
    },
    ProductCategory.JEWELLERY: {
        "jewellery",
        "jewelry",
        "jewel",
        "jewels",
        "earring",
        "earrings",
        "jhumka",
        "jhumkas",
        "necklace",
        "necklaces",
        "choker",
        "chokers",
        "bangle",
        "bangles",
        "bracelet",
        "bracelets",
        "ring",
        "rings",
        "pendant",
        "pendants",
        "tikka",
        "maang",
        "stud",
        "studs",
    },
    ProductCategory.FOOTWEAR: {
        "footwear",
        "shoe",
        "shoes",
        "heel",
        "heels",
        "pump",
        "pumps",
        "sandal",
        "sandals",
        "flat",
        "flats",
        "jutti",
        "juttis",
        "mojari",
        "mojaris",
        "wedge",
        "wedges",
    },
    ProductCategory.MAKEUP: {
        "makeup",
        "cosmetic",
        "cosmetics",
        "lipstick",
        "lipsticks",
        "blush",
        "foundation",
        "kajal",
        "kohl",
        "eyeliner",
        "liner",
        "eyeshadow",
        "mascara",
        "highlighter",
        "compact",
        "powder",
        "setting",
    },
    ProductCategory.CLUTCH: {
        "clutch",
        "clutches",
        "potli",
        "potlis",
        "bag",
        "bags",
        "evening-bag",
    },
    ProductCategory.ACCESSORY: {
        "accessory",
        "accessories",
        "belt",
        "belts",
        "scarf",
        "scarves",
        "stole",
        "stoles",
        "watch",
        "watches",
        "brooch",
        "brooches",
        "sunglasses",
        "shades",
        "hairpin",
        "hairpins",
    },
}


# A canonical subtype and words users may use for it.
SUBTYPE_ALIASES: dict[str, set[str]] = {
    # Outfit
    "saree": {
        "saree",
        "sarees",
        "sari",
        "saris",
    },
    "lehenga": {
        "lehenga",
        "lehengas",
    },
    "gown": {
        "gown",
        "gowns",
        "evening gown",
    },
    "dress": {
        "dress",
        "dresses",
        "maxi",
        "maxi dress",
        "a-line dress",
        "a line dress",
    },
    "anarkali": {
        "anarkali",
        "anarkalis",
        "anarkali suit",
    },
    "kurta": {
        "kurta",
        "kurtas",
        "kurti",
        "kurtis",
        "kurta set",
    },
    "sharara": {
        "sharara",
        "shararas",
        "sharara set",
    },
    "palazzo": {
        "palazzo",
        "palazzos",
        "palazzo set",
    },
    "coord": {
        "coord",
        "coords",
        "co-ord",
        "co-ords",
        "co ord",
        "co ords",
    },
    "indo_western": {
        "indo western",
        "indo-western",
        "fusion",
        "fusion outfit",
    },

    # Jewellery
    "earrings": {
        "earring",
        "earrings",
        "stud",
        "studs",
        "jhumka",
        "jhumkas",
    },
    "necklace": {
        "necklace",
        "necklaces",
    },
    "choker": {
        "choker",
        "chokers",
    },
    "bangles": {
        "bangle",
        "bangles",
    },
    "bracelet": {
        "bracelet",
        "bracelets",
    },
    "ring": {
        "ring",
        "rings",
    },
    "pendant": {
        "pendant",
        "pendants",
    },
    "maang_tikka": {
        "maang tikka",
        "tikka",
    },

    # Footwear
    "heels": {
        "heel",
        "heels",
        "block heel",
        "block heels",
        "kitten heel",
        "kitten heels",
        "strappy heel",
        "strappy heels",
    },
    "pumps": {
        "pump",
        "pumps",
    },
    "sandals": {
        "sandal",
        "sandals",
    },
    "flats": {
        "flat",
        "flats",
    },
    "jutti": {
        "jutti",
        "juttis",
        "mojari",
        "mojaris",
    },
    "wedges": {
        "wedge",
        "wedges",
    },

    # Makeup
    "lipstick": {
        "lipstick",
        "lipsticks",
        "lip color",
    },
    "blush": {
        "blush",
        "blusher",
    },
    "foundation": {
        "foundation",
        "base makeup",
    },
    "kajal": {
        "kajal",
        "kohl",
    },
    "eyeliner": {
        "eyeliner",
        "eye liner",
        "liner",
    },
    "eyeshadow": {
        "eyeshadow",
        "eye shadow",
        "palette",
    },
    "highlighter": {
        "highlighter",
        "glow",
    },
    "compact": {
        "compact",
        "compact powder",
        "powder",
    },
    "mascara": {
        "mascara",
    },
    "setting_spray": {
        "setting spray",
        "makeup fixer",
    },

    # Clutch
    "box_clutch": {
        "box clutch",
    },
    "beaded_clutch": {
        "beaded clutch",
    },
    "metallic_clutch": {
        "metallic clutch",
    },
    "potli": {
        "potli",
        "potli bag",
    },
    "envelope_clutch": {
        "envelope clutch",
        "evening bag",
    },

    # Accessory
    "hair_accessory": {
        "hair accessory",
        "hair accessories",
        "hair pin",
        "hair pins",
        "hairpin",
        "hairpins",
    },
    "belt": {
        "belt",
        "belts",
    },
    "scarf": {
        "scarf",
        "scarves",
    },
    "stole": {
        "stole",
        "stoles",
    },
    "watch": {
        "watch",
        "watches",
    },
    "brooch": {
        "brooch",
        "brooches",
    },
    "sunglasses": {
        "sunglasses",
        "shades",
    },
}


COLOR_ALIASES: dict[str, set[str]] = {
    "black": {
        "black",
    },
    "white": {
        "white",
    },
    "ivory": {
        "ivory",
        "off white",
        "off-white",
    },
    "beige": {
        "beige",
    },
    "nude": {
        "nude",
    },
    "wine": {
        "wine",
        "burgundy",
    },
    "maroon": {
        "maroon",
    },
    "red": {
        "red",
    },
    "pink": {
        "pink",
    },
    "blush": {
        "blush",
        "blush pink",
    },
    "peach": {
        "peach",
    },
    "gold": {
        "gold",
        "golden",
    },
    "rose_gold": {
        "rose gold",
        "rose-gold",
        "rosegold",
    },
    "silver": {
        "silver",
        "silver toned",
        "silver-toned",
    },
    "champagne": {
        "champagne",
    },
    "emerald": {
        "emerald",
        "emerald green",
    },
    "green": {
        "green",
    },
    "navy": {
        "navy",
        "navy blue",
    },
    "blue": {
        "blue",
    },
    "lavender": {
        "lavender",
        "lilac",
    },
    "purple": {
        "purple",
        "violet",
    },
    "brown": {
        "brown",
    },
    "pearl": {
        "pearl",
    },
    "rose": {
        "rose",
    },
    "coral": {
        "coral",
    },
    "plum": {
        "plum",
    },
    "bronze": {
        "bronze",
    },
}


OCCASION_ALIASES: dict[str, set[str]] = {
    "farewell": {
        "farewell",
        "college farewell",
    },
    "wedding": {
        "wedding",
        "shaadi",
    },
    "engagement": {
        "engagement",
    },
    "reception": {
        "reception",
    },
    "sangeet": {
        "sangeet",
    },
    "mehendi": {
        "mehendi",
        "mehndi",
    },
    "diwali": {
        "diwali",
    },
    "party": {
        "party",
        "partywear",
        "party wear",
    },
    "date": {
        "date",
        "date night",
        "date-night",
    },
    "college_event": {
        "college",
        "college event",
        "college_event",
    },
    "office_event": {
        "office",
        "office event",
        "office_event",
    },
    "formal_event": {
        "formal",
        "formal event",
        "formal_event",
    },
    "festive": {
        "festive",
        "festival",
    },
    "casual": {
        "casual",
    },
}


STYLE_ALIASES: dict[str, set[str]] = {
    "minimal": {
        "minimal",
        "minimalist",
        "simple",
    },
    "elegant": {
        "elegant",
        "classy",
    },
    "glam": {
        "glam",
        "glamorous",
    },
    "traditional": {
        "traditional",
        "ethnic",
    },
    "modern": {
        "modern",
        "contemporary",
    },
    "boho": {
        "boho",
        "bohemian",
    },
    "classic": {
        "classic",
    },
    "statement": {
        "statement",
        "bold",
    },
    "royal": {
        "royal",
        "regal",
    },
    "festive": {
        "festive",
    },
    "romantic": {
        "romantic",
    },
    "formal": {
        "formal",
    },
    "casual": {
        "casual",
    },
    "pastel": {
        "pastel",
    },
    "metallic": {
        "metallic",
    },
}


# Words that do not help product relevance.
STOP_WORDS = {
    "a",
    "an",
    "and",
    "or",
    "the",
    "me",
    "my",
    "i",
    "want",
    "need",
    "give",
    "show",
    "find",
    "suggest",
    "recommend",
    "please",
    "for",
    "with",
    "some",
    "options",
    "option",
    "products",
    "product",
    "under",
    "below",
    "within",
    "around",
    "in",
    "of",
    "to",
    "look",
    "looks",
}


# ---------------------------------------------------------------------------
# Parsed natural-language query
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ParsedCatalogQuery:
    raw: str
    category: ProductCategory | None
    subtype: str | None
    color: str | None
    occasion: str | None
    style: str | None
    requested_count: int | None
    tokens: tuple[str, ...]


# ---------------------------------------------------------------------------
# Basic getters
# ---------------------------------------------------------------------------

def get_product_by_id(
    db: Session,
    product_id: UUID,
) -> Product | None:
    """Return a single product by primary key, or None if not found."""

    return db.get(
        Product,
        product_id,
    )


def get_product_by_sku(
    db: Session,
    sku: str,
) -> Product | None:
    """Return a single product by SKU, or None if not found."""

    stmt = select(Product).where(
        Product.sku == sku
    )

    return db.execute(
        stmt
    ).scalar_one_or_none()


def list_products(
    db: Session,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Product], int]:
    """Return a plain paginated list of products."""

    return search_products(
        db=db,
        limit=limit,
        offset=offset,
    )


# ---------------------------------------------------------------------------
# Checkout recovery
# ---------------------------------------------------------------------------

def find_recovery_candidates(
    db: Session,
    *,
    original_product: Product,
    exclude_product_id: UUID,
    max_price_paise: int | None = None,
    limit: int = 5,
) -> list[Product]:
    """Find deterministic replacement candidates.

    Recovery intentionally stays deterministic and catalog-backed.

    Candidates:
    - are different from the failed product
    - stay inside the same category
    - are active
    - are in stock
    - optionally fit the allowed replacement price
    """

    conditions = [
        Product.id != exclude_product_id,
        Product.category
        == original_product.category,
        Product.is_active.is_(True),
        Product.stock_quantity > 0,
    ]

    if max_price_paise is not None:
        conditions.append(
            Product.price_paise
            <= max_price_paise
        )

    statement = (
        select(Product)
        .where(*conditions)
        .order_by(
            Product.price_paise.asc(),
            Product.name.asc(),
        )
        .limit(limit)
    )

    return list(
        db.scalars(statement).all()
    )


# ---------------------------------------------------------------------------
# Main catalog search
# ---------------------------------------------------------------------------

def search_products(
    db: Session,
    *,
    category: ProductCategory | None = None,
    min_price_paise: int | None = None,
    max_price_paise: int | None = None,
    primary_color: str | None = None,
    occasion: str | None = None,
    style: str | None = None,
    material: str | None = None,
    in_stock: bool | None = None,
    is_active: bool | None = None,
    query: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Product], int]:
    """Search the real merchant catalog.

    Explicit keyword arguments are treated as authoritative filters.

    The optional natural-language `query` is parsed for:
    - category
    - subtype
    - primary color
    - occasion
    - style
    - requested option count

    Example:

        query="show me 5 black sarees for farewell"

    is interpreted approximately as:

        category=OUTFIT
        subtype=saree
        color=black
        occasion=farewell
        requested_count=5

    The result is still composed entirely of existing Product rows.

    The function intentionally uses Python relevance ranking after the
    database-level business filters. With a demo catalog of hundreds of
    products this keeps behavior deterministic and portable across PostgreSQL
    and SQLite tests.

    Returns:
        (items, total_count)
    """

    parsed = (
        _parse_catalog_query(query)
        if query
        else None
    )

    effective_category = (
        category
        if category is not None
        else (
            parsed.category
            if parsed
            else None
        )
    )

    effective_color = (
        _normalize_color(primary_color)
        if primary_color
        else None
    )

    effective_occasion = (
        _normalize_occasion(occasion)
        if occasion
        else None
    )

    effective_style = (
        _normalize_style(style)
        if style
        else None
    )

    conditions = []

    # ------------------------------------------------------------------
    # Authoritative database filters
    # ------------------------------------------------------------------

    if effective_category is not None:
        conditions.append(
            Product.category
            == effective_category
        )

    if min_price_paise is not None:
        conditions.append(
            Product.price_paise
            >= min_price_paise
        )

    if max_price_paise is not None:
        conditions.append(
            Product.price_paise
            <= max_price_paise
        )

    # Explicit color arg remains strict.
    if primary_color is not None:
        conditions.append(
            func.lower(
                Product.primary_color
            )
            == effective_color.lower()
        )

    # Explicit occasion arg remains strict.
    if occasion is not None:
        conditions.append(
            _json_array_contains(
                Product.occasion_tags,
                effective_occasion,
            )
        )

    # Explicit style arg remains strict.
    if style is not None:
        conditions.append(
            _json_array_contains(
                Product.style_tags,
                effective_style,
            )
        )

    if material is not None:
        conditions.append(
            func.lower(
                Product.material
            ).contains(
                material.lower()
            )
        )

    if in_stock is True:
        conditions.append(
            Product.stock_quantity > 0
        )
    elif in_stock is False:
        conditions.append(
            Product.stock_quantity <= 0
        )

    if is_active is not None:
        conditions.append(
            Product.is_active == is_active
        )

    statement = select(Product)

    if conditions:
        statement = statement.where(
            *conditions
        )

    # Stable base ordering before relevance ranking.
    statement = statement.order_by(
        Product.created_at.desc(),
        Product.name.asc(),
    )

    candidates = list(
        db.execute(
            statement
        ).scalars().all()
    )

    # No natural-language search -> normal pagination.
    if not parsed:
        total = len(candidates)

        return (
            candidates[
                offset:
                offset + max(1, limit)
            ],
            total,
        )

    # ------------------------------------------------------------------
    # Natural-language relevance
    # ------------------------------------------------------------------

    ranked = _rank_candidates(
        candidates,
        parsed=parsed,
        explicit_color=(
            primary_color is not None
        ),
        explicit_occasion=(
            occasion is not None
        ),
        explicit_style=(
            style is not None
        ),
    )

    # If the caller left the default 20 and the user explicitly asked for
    # "5 sarees", "3 heels", etc., use that as the number of choices.
    effective_limit = max(
        1,
        limit,
    )

    if (
        parsed.requested_count
        is not None
        and limit == 20
    ):
        effective_limit = (
            parsed.requested_count
        )

    # Keep prompt-controlled result sizes bounded.
    effective_limit = min(
        effective_limit,
        20,
    )

    total = len(ranked)

    items = ranked[
        offset:
        offset + effective_limit
    ]

    return items, total


# ---------------------------------------------------------------------------
# Natural-language parsing
# ---------------------------------------------------------------------------

def _parse_catalog_query(
    query: str,
) -> ParsedCatalogQuery:
    normalized = _normalize_text(
        query
    )

    category = (
        _detect_category(
            normalized
        )
    )

    subtype = (
        _detect_alias(
            normalized,
            SUBTYPE_ALIASES,
        )
    )

    color = (
        _detect_alias(
            normalized,
            COLOR_ALIASES,
        )
    )

    occasion = (
        _detect_alias(
            normalized,
            OCCASION_ALIASES,
        )
    )

    style = (
        _detect_alias(
            normalized,
            STYLE_ALIASES,
        )
    )

    requested_count = (
        _detect_requested_count(
            normalized,
            subtype=subtype,
        )
    )

    tokens = tuple(
        token
        for token in re.findall(
            r"[a-z0-9]+",
            normalized,
        )
        if (
            token not in STOP_WORDS
            and not token.isdigit()
            and len(token) >= 2
        )
    )

    return ParsedCatalogQuery(
        raw=normalized,
        category=category,
        subtype=subtype,
        color=color,
        occasion=occasion,
        style=style,
        requested_count=requested_count,
        tokens=tokens,
    )


def _detect_category(
    normalized_query: str,
) -> ProductCategory | None:
    best_category: (
        ProductCategory | None
    ) = None

    best_length = 0

    for (
        category,
        keywords,
    ) in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            if _phrase_present(
                normalized_query,
                keyword,
            ):
                keyword_length = len(
                    keyword
                )

                if (
                    keyword_length
                    > best_length
                ):
                    best_category = category
                    best_length = (
                        keyword_length
                    )

    return best_category


def _detect_alias(
    normalized_query: str,
    aliases: dict[
        str,
        set[str],
    ],
) -> str | None:
    best_key: str | None = None
    best_length = 0

    for canonical, values in (
        aliases.items()
    ):
        for value in values:
            if _phrase_present(
                normalized_query,
                value,
            ):
                length = len(value)

                if length > best_length:
                    best_key = canonical
                    best_length = length

    return best_key


def _detect_requested_count(
    normalized_query: str,
    *,
    subtype: str | None,
) -> int | None:
    """Detect option counts such as "5 sarees".

    We intentionally do not treat every number as a product count because
    numbers in shopping prompts are commonly budgets.

    Examples:
        "5 sarees" -> 5
        "show 3 heels" -> 3
        "under 10000" -> None
    """

    if subtype is None:
        return None

    aliases = (
        SUBTYPE_ALIASES.get(
            subtype,
            set(),
        )
    )

    for alias in sorted(
        aliases,
        key=len,
        reverse=True,
    ):
        escaped = re.escape(
            _normalize_text(alias)
        )

        pattern = (
            rf"\b([1-9]|1[0-9]|20)"
            rf"\s+{escaped}\b"
        )

        match = re.search(
            pattern,
            normalized_query,
        )

        if match:
            return int(
                match.group(1)
            )

    # Also support:
    # "show me 5 options of sarees"
    option_match = re.search(
        r"\b([1-9]|1[0-9]|20)"
        r"\s+(?:options?|choices?)\b",
        normalized_query,
    )

    if option_match:
        return int(
            option_match.group(1)
        )

    return None


# ---------------------------------------------------------------------------
# Ranking
# ---------------------------------------------------------------------------

def _rank_candidates(
    products: list[Product],
    *,
    parsed: ParsedCatalogQuery,
    explicit_color: bool,
    explicit_occasion: bool,
    explicit_style: bool,
) -> list[Product]:
    """Rank real catalog rows by deterministic query relevance.

    Important behavior:
    - subtype is the strongest inferred preference
    - color is next
    - occasion/style improve relevance
    - active / in-stock products receive a small preference
    - no synthetic product is ever added
    """

    ranked: list[
        tuple[int, Product]
    ] = []

    strong_matches: list[
        tuple[int, Product]
    ] = []

    subtype_matches: list[
        tuple[int, Product]
    ] = []

    for product in products:
        score = _product_score(
            product,
            parsed,
        )

        if score <= 0:
            continue

        row = (
            score,
            product,
        )

        ranked.append(row)

        subtype_ok = (
            parsed.subtype is None
            or _product_matches_subtype(
                product,
                parsed.subtype,
            )
        )

        color_ok = (
            parsed.color is None
            or explicit_color
            or _product_matches_color(
                product,
                parsed.color,
            )
        )

        occasion_ok = (
            parsed.occasion is None
            or explicit_occasion
            or _product_matches_occasion(
                product,
                parsed.occasion,
            )
        )

        style_ok = (
            parsed.style is None
            or explicit_style
            or _product_matches_style(
                product,
                parsed.style,
            )
        )

        if subtype_ok:
            subtype_matches.append(
                row
            )

        if (
            subtype_ok
            and color_ok
            and occasion_ok
            and style_ok
        ):
            strong_matches.append(
                row
            )

    # ------------------------------------------------------------------
    # Progressive fallback
    #
    # 1. Exact inferred subtype + color + occasion + style.
    # 2. If there are too few, retain subtype matches.
    # 3. If no subtype was requested, use overall relevance.
    #
    # This never changes explicit function filters.
    # ------------------------------------------------------------------

    wanted = (
        parsed.requested_count
        or 5
    )

    selected: list[
        tuple[int, Product]
    ]

    if (
        parsed.subtype
        and len(strong_matches)
        >= min(wanted, 3)
    ):
        selected = strong_matches

    elif (
        parsed.subtype
        and subtype_matches
    ):
        selected = subtype_matches

    else:
        selected = ranked

    selected.sort(
        key=lambda item: (
            -item[0],
            item[1].price_paise,
            item[1].name.lower(),
            str(item[1].id),
        )
    )

    # Deduplicate by real product ID.
    seen: set[UUID] = set()
    result: list[Product] = []

    for _, product in selected:
        if product.id in seen:
            continue

        seen.add(product.id)
        result.append(product)

    return result


def _product_score(
    product: Product,
    parsed: ParsedCatalogQuery,
) -> int:
    text = _product_search_text(
        product
    )

    score = 0

    # Category — strong signal.
    if (
        parsed.category is not None
        and product.category
        == parsed.category
    ):
        score += 40

    # Product subtype — strongest semantic signal.
    if (
        parsed.subtype is not None
        and _product_matches_subtype(
            product,
            parsed.subtype,
        )
    ):
        score += 100

    # Color.
    if (
        parsed.color is not None
        and _product_matches_color(
            product,
            parsed.color,
        )
    ):
        score += 45

    # Occasion.
    if (
        parsed.occasion is not None
        and _product_matches_occasion(
            product,
            parsed.occasion,
        )
    ):
        score += 35

    # Style.
    if (
        parsed.style is not None
        and _product_matches_style(
            product,
            parsed.style,
        )
    ):
        score += 25

    # General useful tokens.
    for token in parsed.tokens:
        if token in text:
            score += 4

    # Commerce quality preference.
    if product.is_active:
        score += 4

    if product.stock_quantity > 0:
        score += 6

    return score


# ---------------------------------------------------------------------------
# Product matching helpers
# ---------------------------------------------------------------------------

def _product_matches_subtype(
    product: Product,
    subtype: str,
) -> bool:
    aliases = (
        SUBTYPE_ALIASES.get(
            subtype,
            {subtype},
        )
    )

    text = _product_search_text(
        product
    )

    return any(
        _normalize_text(alias)
        in text
        for alias in aliases
    )


def _product_matches_color(
    product: Product,
    color: str,
) -> bool:
    normalized_target = (
        _normalize_color(color)
    )

    primary = _normalize_text(
        product.primary_color or ""
    ).replace(
        " ",
        "_",
    )

    if primary == normalized_target:
        return True

    secondary = [
        _normalize_text(value).replace(
            " ",
            "_",
        )
        for value in (
            product.secondary_colors
            or []
        )
    ]

    if normalized_target in secondary:
        return True

    aliases = (
        COLOR_ALIASES.get(
            normalized_target,
            {normalized_target},
        )
    )

    text = _product_search_text(
        product
    )

    return any(
        _normalize_text(alias)
        in text
        for alias in aliases
    )


def _product_matches_occasion(
    product: Product,
    occasion: str,
) -> bool:
    target = (
        _normalize_occasion(
            occasion
        )
    )

    product_tags = {
        _normalize_occasion(tag)
        for tag in (
            product.occasion_tags
            or []
        )
    }

    if target in product_tags:
        return True

    aliases = (
        OCCASION_ALIASES.get(
            target,
            {target},
        )
    )

    text = _product_search_text(
        product
    )

    return any(
        _normalize_text(alias)
        in text
        for alias in aliases
    )


def _product_matches_style(
    product: Product,
    style: str,
) -> bool:
    target = _normalize_style(
        style
    )

    product_tags = {
        _normalize_style(tag)
        for tag in (
            product.style_tags
            or []
        )
    }

    if target in product_tags:
        return True

    aliases = (
        STYLE_ALIASES.get(
            target,
            {target},
        )
    )

    text = _product_search_text(
        product
    )

    return any(
        _normalize_text(alias)
        in text
        for alias in aliases
    )


def _product_search_text(
    product: Product,
) -> str:
    values: list[str] = [
        product.sku or "",
        product.name or "",
        product.description or "",
        product.primary_color or "",
        product.material or "",
        product.category.value,
    ]

    values.extend(
        product.secondary_colors
        or []
    )

    values.extend(
        product.style_tags
        or []
    )

    values.extend(
        product.occasion_tags
        or []
    )

    return " ".join(
        _normalize_text(value)
        for value in values
        if value
    )


# ---------------------------------------------------------------------------
# Normalization
# ---------------------------------------------------------------------------

def _normalize_text(
    value: str,
) -> str:
    value = value.lower().strip()

    value = value.replace(
        "_",
        " ",
    )

    value = value.replace(
        "-",
        " ",
    )

    value = re.sub(
        r"[^a-z0-9\s]",
        " ",
        value,
    )

    value = re.sub(
        r"\s+",
        " ",
        value,
    )

    return value.strip()


def _normalize_color(
    value: str,
) -> str:
    normalized = _normalize_text(
        value
    )

    for canonical, aliases in (
        COLOR_ALIASES.items()
    ):
        if (
            normalized
            == _normalize_text(
                canonical
            )
            or normalized
            in {
                _normalize_text(alias)
                for alias in aliases
            }
        ):
            return canonical

    return normalized.replace(
        " ",
        "_",
    )


def _normalize_occasion(
    value: str,
) -> str:
    normalized = _normalize_text(
        value
    )

    for canonical, aliases in (
        OCCASION_ALIASES.items()
    ):
        if (
            normalized
            == _normalize_text(
                canonical
            )
            or normalized
            in {
                _normalize_text(alias)
                for alias in aliases
            }
        ):
            return canonical

    return normalized.replace(
        " ",
        "_",
    )


def _normalize_style(
    value: str,
) -> str:
    normalized = _normalize_text(
        value
    )

    for canonical, aliases in (
        STYLE_ALIASES.items()
    ):
        if (
            normalized
            == _normalize_text(
                canonical
            )
            or normalized
            in {
                _normalize_text(alias)
                for alias in aliases
            }
        ):
            return canonical

    return normalized.replace(
        " ",
        "_",
    )


def _phrase_present(
    normalized_text: str,
    phrase: str,
) -> bool:
    normalized_phrase = (
        _normalize_text(
            phrase
        )
    )

    pattern = (
        r"(?<![a-z0-9])"
        + re.escape(
            normalized_phrase
        )
        + r"(?![a-z0-9])"
    )

    return bool(
        re.search(
            pattern,
            normalized_text,
        )
    )


# ---------------------------------------------------------------------------
# Portable JSON filter helper
# ---------------------------------------------------------------------------

def _json_array_contains(
    column,
    value: str,
):
    """Build a portable JSON-array string predicate.

    PostgreSQL and SQLite tests can both evaluate this representation because
    SQLAlchemy's JSON value is cast to text before matching.

    This remains useful for explicit filters. Natural-language ranking uses
    the already-loaded Product values directly.
    """

    needle = (
        f'"{value}"'
    )

    return func.lower(
        func.cast(
            column,
            Text,
        )
    ).contains(
        needle.lower()
    )