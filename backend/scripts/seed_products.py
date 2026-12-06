"""
Large OccasionCart merchant catalog seeder.

Creates a deterministic 600-product synthetic catalog for prototype/demo use.

Target catalog:
- OUTFIT: 220
- JEWELLERY: 120
- FOOTWEAR: 90
- MAKEUP: 70
- CLUTCH: 50
- ACCESSORY: 50
--------------------------------
TOTAL: 600

Important:
- Prices are stored in integer paise.
- Every generated product gets an image_url.
- Product subtype is stored in style_tags because the Product model does not
  have a dedicated subtype column.
- Safe to rerun:
    * New SKUs are inserted.
    * Existing SKUs are not duplicated.
    * Existing synthetic products with missing image_url are repaired.
- A small number of products are intentionally out of stock / inactive so
  checkout recovery demos keep working.

Usage from backend project root:

    python -m scripts.seed_products
"""

from __future__ import annotations

import random
import re
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.product import Product, ProductCategory


# ---------------------------------------------------------------------------
# Deterministic generation
# ---------------------------------------------------------------------------

SEED = 2026
RNG = random.Random(SEED)


# ---------------------------------------------------------------------------
# Shared vocabulary
# ---------------------------------------------------------------------------

GLOBAL_OCCASIONS = [
    "wedding",
    "engagement",
    "reception",
    "sangeet",
    "mehendi",
    "diwali",
    "farewell",
    "college_event",
    "party",
    "date",
    "office_event",
    "festive",
    "formal_event",
    "casual",
]

GLOBAL_STYLES = [
    "royal",
    "traditional",
    "minimal",
    "modern",
    "elegant",
    "festive",
    "statement",
    "romantic",
    "formal",
    "casual",
    "boho",
    "glam",
    "classic",
    "pastel",
    "metallic",
    "contemporary",
]

CATEGORY_COLORS: dict[ProductCategory, list[str]] = {
    ProductCategory.OUTFIT: [
        "black",
        "white",
        "ivory",
        "beige",
        "wine",
        "maroon",
        "red",
        "pink",
        "blush",
        "peach",
        "gold",
        "silver",
        "emerald",
        "green",
        "navy",
        "blue",
        "lavender",
        "purple",
        "brown",
    ],
    ProductCategory.JEWELLERY: [
        "gold",
        "rose_gold",
        "silver",
        "pearl",
        "champagne",
        "emerald",
        "ruby",
        "black",
        "white",
        "pink",
    ],
    ProductCategory.FOOTWEAR: [
        "black",
        "white",
        "ivory",
        "beige",
        "nude",
        "gold",
        "silver",
        "champagne",
        "maroon",
        "wine",
        "pink",
        "brown",
        "navy",
    ],
    ProductCategory.MAKEUP: [
        "nude",
        "rose",
        "pink",
        "peach",
        "red",
        "wine",
        "maroon",
        "brown",
        "black",
        "beige",
        "gold",
        "bronze",
        "coral",
        "plum",
    ],
    ProductCategory.CLUTCH: [
        "black",
        "ivory",
        "beige",
        "gold",
        "silver",
        "champagne",
        "rose_gold",
        "maroon",
        "wine",
        "emerald",
        "navy",
        "pink",
        "blush",
    ],
    ProductCategory.ACCESSORY: [
        "black",
        "white",
        "ivory",
        "beige",
        "gold",
        "silver",
        "rose_gold",
        "brown",
        "pink",
        "blush",
        "maroon",
        "emerald",
        "navy",
        "lavender",
    ],
}


# ---------------------------------------------------------------------------
# Image pools
#
# These are category-appropriate, stable Unsplash image URLs.
# We intentionally reuse curated images instead of generating fake image URLs.
# Every product receives an image.
# ---------------------------------------------------------------------------

CATEGORY_IMAGE_URLS: dict[ProductCategory, list[str]] = {
    ProductCategory.OUTFIT: [
        "https://images.unsplash.com/photo-1583391733956-6c78276477e2?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1610030469983-98e550d6193c?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1595777457583-95e059d581b8?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1566174053879-31528523f8ae?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1594633312681-425c7b97ccd1?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1539008835657-9e8e9680c956?auto=format&fit=crop&w=900&q=85",
    ],
    ProductCategory.JEWELLERY: [
        "https://images.unsplash.com/photo-1515562141207-7a88fb7ce338?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1535632066927-ab7c9ab60908?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1617038220319-276d3cfab638?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1599643478518-a784e5dc4c8f?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1605100804763-247f67b3557e?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1602173574767-37ac01994b2a?auto=format&fit=crop&w=900&q=85",
    ],
    ProductCategory.FOOTWEAR: [
        "https://images.unsplash.com/photo-1543163521-1bf539c55dd2?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1560343090-f0409e92791a?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1542291026-7eec264c27ff?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1549298916-b41d501d3772?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1543508282-6319a3e2621f?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1495555961986-6d4c1ecb7be3?auto=format&fit=crop&w=900&q=85",
    ],
    ProductCategory.MAKEUP: [
        "https://images.unsplash.com/photo-1522335789203-aabd1fc54bc9?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1596462502278-27bfdc403348?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1512496015851-a90fb38ba796?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1598440947619-2c35fc9aa908?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1571781926291-c477ebfd024b?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1586495777744-4413f21062fa?auto=format&fit=crop&w=900&q=85",
    ],
    ProductCategory.CLUTCH: [
        "https://images.unsplash.com/photo-1584917865442-de89df76afd3?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1566150905458-1bf1fc113f0d?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1559563458-527698bf5295?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1594223274512-ad4803739b7c?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1564422170194-896b89110ef8?auto=format&fit=crop&w=900&q=85",
    ],
    ProductCategory.ACCESSORY: [
        "https://images.unsplash.com/photo-1611652022419-a9419f74343d?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1573408301185-9146fe634ad0?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1506193095-80bc749473f2?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1523779917675-b6ed3a42a561?auto=format&fit=crop&w=900&q=85",
        "https://images.unsplash.com/photo-1523170335258-f5ed11844a49?auto=format&fit=crop&w=900&q=85",
    ],
}


# ---------------------------------------------------------------------------
# Product type specification
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ProductTypeSpec:
    """
    A concrete subtype inside one top-level ProductCategory.

    Example:
        category = OUTFIT
        name = "Satin Saree"
        count = 16
    """

    name: str
    count: int
    materials: list[str]
    styles: list[str]
    occasions: list[str]
    colors: list[str] | None = None
    search_aliases: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class CategorySpec:
    category: ProductCategory
    sku_prefix: str
    price_range_paise: tuple[int, int]
    product_types: list[ProductTypeSpec]
    zero_stock_count: int
    inactive_count: int

    @property
    def count(self) -> int:
        return sum(product_type.count for product_type in self.product_types)


# ---------------------------------------------------------------------------
# Catalog definition
# ---------------------------------------------------------------------------

CATEGORY_SPECS: list[CategorySpec] = [
    # -----------------------------------------------------------------------
    # OUTFIT — 220
    # -----------------------------------------------------------------------
    CategorySpec(
        category=ProductCategory.OUTFIT,
        sku_prefix="OF",
        price_range_paise=(70000, 800000),
        zero_stock_count=8,
        inactive_count=4,
        product_types=[
            ProductTypeSpec(
                name="Satin Saree",
                count=18,
                materials=["satin"],
                styles=["elegant", "minimal", "glam", "modern"],
                occasions=["farewell", "party", "reception", "date", "college_event"],
                search_aliases=["saree", "sari", "farewell saree"],
            ),
            ProductTypeSpec(
                name="Georgette Saree",
                count=16,
                materials=["georgette"],
                styles=["elegant", "modern", "festive", "glam"],
                occasions=["farewell", "wedding", "party", "reception", "festive"],
                search_aliases=["saree", "sari"],
            ),
            ProductTypeSpec(
                name="Chiffon Saree",
                count=12,
                materials=["chiffon"],
                styles=["minimal", "romantic", "elegant", "classic"],
                occasions=["farewell", "party", "date", "college_event"],
                search_aliases=["saree", "sari"],
            ),
            ProductTypeSpec(
                name="Organza Saree",
                count=12,
                materials=["organza"],
                styles=["elegant", "pastel", "modern", "statement"],
                occasions=["farewell", "engagement", "reception", "party"],
                search_aliases=["saree", "sari"],
            ),
            ProductTypeSpec(
                name="Silk Saree",
                count=14,
                materials=["silk", "art silk"],
                styles=["traditional", "royal", "classic", "festive"],
                occasions=["wedding", "diwali", "festive", "engagement", "reception"],
                search_aliases=["saree", "sari", "traditional saree"],
            ),
            ProductTypeSpec(
                name="Embroidered Saree",
                count=12,
                materials=["georgette", "organza", "silk blend"],
                styles=["festive", "statement", "royal", "glam"],
                occasions=["wedding", "reception", "sangeet", "farewell", "party"],
                search_aliases=["saree", "sari"],
            ),
            ProductTypeSpec(
                name="Sequin Saree",
                count=10,
                materials=["georgette", "sequin fabric"],
                styles=["glam", "statement", "modern"],
                occasions=["farewell", "party", "reception", "sangeet"],
                search_aliases=["saree", "sari", "party saree"],
            ),
            ProductTypeSpec(
                name="Printed Saree",
                count=8,
                materials=["cotton blend", "chiffon"],
                styles=["casual", "modern", "minimal"],
                occasions=["college_event", "farewell", "casual", "office_event"],
                search_aliases=["saree", "sari"],
            ),
            ProductTypeSpec(
                name="Embroidered Lehenga",
                count=14,
                materials=["silk", "velvet", "georgette"],
                styles=["royal", "traditional", "statement", "festive"],
                occasions=["wedding", "engagement", "sangeet", "reception"],
                search_aliases=["lehenga", "lehenga set"],
            ),
            ProductTypeSpec(
                name="A-Line Lehenga",
                count=10,
                materials=["silk blend", "georgette"],
                styles=["elegant", "traditional", "modern"],
                occasions=["wedding", "engagement", "sangeet"],
                search_aliases=["lehenga"],
            ),
            ProductTypeSpec(
                name="Festive Lehenga",
                count=8,
                materials=["brocade", "art silk"],
                styles=["festive", "traditional", "royal"],
                occasions=["diwali", "wedding", "festive", "sangeet"],
                search_aliases=["lehenga"],
            ),
            ProductTypeSpec(
                name="Anarkali Suit",
                count=14,
                materials=["georgette", "cotton blend", "silk blend"],
                styles=["traditional", "elegant", "festive"],
                occasions=["wedding", "diwali", "festive", "farewell"],
                search_aliases=["anarkali", "suit", "suit set"],
            ),
            ProductTypeSpec(
                name="Sharara Set",
                count=10,
                materials=["georgette", "silk blend"],
                styles=["traditional", "festive", "statement"],
                occasions=["mehendi", "sangeet", "wedding", "diwali"],
                search_aliases=["sharara", "sharara suit"],
            ),
            ProductTypeSpec(
                name="Festive Kurta Set",
                count=10,
                materials=["cotton blend", "silk blend", "brocade"],
                styles=["traditional", "minimal", "festive"],
                occasions=["diwali", "festive", "office_event", "college_event"],
                search_aliases=["kurta", "kurti", "kurta set"],
            ),
            ProductTypeSpec(
                name="Palazzo Set",
                count=8,
                materials=["rayon blend", "cotton blend"],
                styles=["modern", "minimal", "casual"],
                occasions=["college_event", "office_event", "farewell", "casual"],
                search_aliases=["palazzo", "palazzo suit"],
            ),
            ProductTypeSpec(
                name="Indo-Western Set",
                count=10,
                materials=["crepe", "satin", "georgette"],
                styles=["modern", "statement", "glam"],
                occasions=["farewell", "party", "sangeet", "college_event"],
                search_aliases=["indo western", "fusion outfit"],
            ),
            ProductTypeSpec(
                name="Evening Gown",
                count=10,
                materials=["satin", "georgette", "crepe"],
                styles=["elegant", "glam", "formal"],
                occasions=["farewell", "party", "reception", "formal_event"],
                search_aliases=["gown", "evening gown"],
            ),
            ProductTypeSpec(
                name="Maxi Dress",
                count=8,
                materials=["chiffon", "crepe", "cotton blend"],
                styles=["modern", "romantic", "minimal"],
                occasions=["farewell", "party", "date", "college_event"],
                search_aliases=["dress", "maxi", "maxi dress"],
            ),
            ProductTypeSpec(
                name="A-Line Dress",
                count=8,
                materials=["crepe", "cotton blend"],
                styles=["classic", "modern", "minimal"],
                occasions=["farewell", "office_event", "college_event", "date"],
                search_aliases=["dress", "a line dress"],
            ),
            ProductTypeSpec(
                name="Festive Co-ord Set",
                count=8,
                materials=["satin", "cotton blend", "silk blend"],
                styles=["modern", "minimal", "festive"],
                occasions=["farewell", "diwali", "party", "college_event"],
                search_aliases=["coord", "co ord", "co-ord"],
            ),
        ],
    ),

    # -----------------------------------------------------------------------
    # JEWELLERY — 120
    # -----------------------------------------------------------------------
    CategorySpec(
        category=ProductCategory.JEWELLERY,
        sku_prefix="JW",
        price_range_paise=(25000, 350000),
        zero_stock_count=5,
        inactive_count=2,
        product_types=[
            ProductTypeSpec(
                name="Statement Earrings",
                count=16,
                materials=["gold-plated brass", "cubic zirconia", "alloy"],
                styles=["statement", "glam", "modern", "elegant"],
                occasions=["farewell", "party", "reception", "college_event"],
                search_aliases=["earrings", "earring"],
            ),
            ProductTypeSpec(
                name="Pearl Drop Earrings",
                count=14,
                materials=["pearl", "gold-plated brass"],
                styles=["elegant", "minimal", "classic", "romantic"],
                occasions=["farewell", "engagement", "date", "office_event"],
                search_aliases=["earrings", "pearl earrings"],
            ),
            ProductTypeSpec(
                name="Oxidised Jhumkas",
                count=12,
                materials=["oxidised silver", "alloy"],
                styles=["traditional", "boho", "statement"],
                occasions=["farewell", "college_event", "mehendi", "festive"],
                search_aliases=["earrings", "jhumka", "jhumkas", "oxidised earrings"],
            ),
            ProductTypeSpec(
                name="Kundan Necklace",
                count=14,
                materials=["kundan", "gold-plated brass"],
                styles=["royal", "traditional", "festive"],
                occasions=["wedding", "engagement", "reception", "sangeet"],
                search_aliases=["necklace", "kundan"],
            ),
            ProductTypeSpec(
                name="Layered Necklace",
                count=8,
                materials=["alloy", "pearl", "gold-plated brass"],
                styles=["modern", "statement", "elegant"],
                occasions=["farewell", "party", "reception"],
                search_aliases=["necklace", "layered necklace"],
            ),
            ProductTypeSpec(
                name="Polki Choker",
                count=12,
                materials=["polki", "gold-plated brass"],
                styles=["royal", "traditional", "statement"],
                occasions=["wedding", "engagement", "reception", "sangeet"],
                search_aliases=["choker", "necklace"],
            ),
            ProductTypeSpec(
                name="Bangle Set",
                count=10,
                materials=["metal", "enamel", "gold-plated brass"],
                styles=["traditional", "festive", "classic"],
                occasions=["wedding", "mehendi", "diwali", "festive"],
                search_aliases=["bangles", "bangle", "bracelets"],
            ),
            ProductTypeSpec(
                name="Minimal Bracelet",
                count=10,
                materials=["stainless steel", "cubic zirconia", "alloy"],
                styles=["minimal", "modern", "elegant"],
                occasions=["farewell", "date", "office_event", "party"],
                search_aliases=["bracelet", "bracelets"],
            ),
            ProductTypeSpec(
                name="Cocktail Ring",
                count=8,
                materials=["cubic zirconia", "alloy"],
                styles=["statement", "glam", "modern"],
                occasions=["farewell", "party", "reception"],
                search_aliases=["ring", "rings"],
            ),
            ProductTypeSpec(
                name="Minimal Pendant",
                count=6,
                materials=["stainless steel", "gold-plated brass"],
                styles=["minimal", "classic", "modern"],
                occasions=["date", "farewell", "office_event"],
                search_aliases=["pendant", "necklace"],
            ),
            ProductTypeSpec(
                name="Maang Tikka",
                count=6,
                materials=["kundan", "pearl", "gold-plated brass"],
                styles=["traditional", "royal", "festive"],
                occasions=["wedding", "mehendi", "sangeet"],
                search_aliases=["maang tikka", "tikka"],
            ),
            ProductTypeSpec(
                name="Diamond-Style Studs",
                count=4,
                materials=["cubic zirconia", "alloy"],
                styles=["minimal", "classic", "elegant"],
                occasions=["farewell", "office_event", "date"],
                search_aliases=["studs", "earrings"],
            ),
        ],
    ),

    # -----------------------------------------------------------------------
    # FOOTWEAR — 90
    # -----------------------------------------------------------------------
    CategorySpec(
        category=ProductCategory.FOOTWEAR,
        sku_prefix="FW",
        price_range_paise=(50000, 350000),
        zero_stock_count=4,
        inactive_count=2,
        product_types=[
            ProductTypeSpec(
                name="Block Heels",
                count=16,
                materials=["faux leather", "suede", "satin"],
                styles=["elegant", "modern", "minimal"],
                occasions=["farewell", "party", "reception", "office_event"],
                search_aliases=["heels", "block heel", "block heels"],
            ),
            ProductTypeSpec(
                name="Strappy Heels",
                count=14,
                materials=["faux leather", "metallic finish"],
                styles=["glam", "modern", "statement"],
                occasions=["farewell", "party", "date", "reception"],
                search_aliases=["heels", "strappy heels"],
            ),
            ProductTypeSpec(
                name="Kitten Heels",
                count=10,
                materials=["faux leather", "satin"],
                styles=["classic", "elegant", "minimal"],
                occasions=["farewell", "office_event", "formal_event", "date"],
                search_aliases=["heels", "kitten heels"],
            ),
            ProductTypeSpec(
                name="Classic Pumps",
                count=10,
                materials=["faux leather", "suede"],
                styles=["formal", "classic", "elegant"],
                occasions=["formal_event", "office_event", "farewell", "party"],
                search_aliases=["pumps", "heels"],
            ),
            ProductTypeSpec(
                name="Metallic Sandals",
                count=10,
                materials=["metallic finish", "faux leather"],
                styles=["festive", "glam", "modern"],
                occasions=["wedding", "party", "reception", "sangeet"],
                search_aliases=["sandals", "metallic sandals"],
            ),
            ProductTypeSpec(
                name="Embroidered Juttis",
                count=12,
                materials=["embroidered fabric", "faux leather"],
                styles=["traditional", "festive", "boho"],
                occasions=["wedding", "mehendi", "diwali", "festive"],
                search_aliases=["jutti", "juttis", "mojari"],
            ),
            ProductTypeSpec(
                name="Elegant Flats",
                count=10,
                materials=["faux leather", "suede"],
                styles=["minimal", "casual", "elegant"],
                occasions=["college_event", "office_event", "farewell", "casual"],
                search_aliases=["flats", "flat sandals"],
            ),
            ProductTypeSpec(
                name="Party Wedges",
                count=8,
                materials=["faux leather", "metallic finish"],
                styles=["modern", "glam", "elegant"],
                occasions=["farewell", "party", "reception"],
                search_aliases=["wedges", "wedge heels"],
            ),
        ],
    ),

    # -----------------------------------------------------------------------
    # MAKEUP — 70
    # -----------------------------------------------------------------------
    CategorySpec(
        category=ProductCategory.MAKEUP,
        sku_prefix="MK",
        price_range_paise=(20000, 180000),
        zero_stock_count=3,
        inactive_count=2,
        product_types=[
            ProductTypeSpec(
                name="Matte Lipstick",
                count=12,
                materials=["matte finish"],
                styles=["glam", "classic", "modern"],
                occasions=["farewell", "party", "date", "wedding"],
                search_aliases=["lipstick", "lip color"],
            ),
            ProductTypeSpec(
                name="Cream Blush",
                count=8,
                materials=["dewy finish"],
                styles=["romantic", "minimal", "modern"],
                occasions=["farewell", "date", "party", "college_event"],
                search_aliases=["blush"],
            ),
            ProductTypeSpec(
                name="Liquid Foundation",
                count=8,
                materials=["long-wear formula"],
                styles=["classic", "minimal", "glam"],
                occasions=["wedding", "farewell", "party", "office_event"],
                search_aliases=["foundation", "base makeup"],
            ),
            ProductTypeSpec(
                name="Kajal",
                count=7,
                materials=["long-wear formula"],
                styles=["classic", "traditional", "glam"],
                occasions=["farewell", "wedding", "college_event", "festive"],
                colors=["black", "brown"],
                search_aliases=["kajal", "kohl"],
            ),
            ProductTypeSpec(
                name="Liquid Eyeliner",
                count=7,
                materials=["long-wear formula"],
                styles=["classic", "glam", "modern"],
                occasions=["farewell", "party", "date"],
                colors=["black", "brown"],
                search_aliases=["eyeliner", "liner"],
            ),
            ProductTypeSpec(
                name="Eyeshadow Palette",
                count=8,
                materials=["shimmer finish", "matte finish"],
                styles=["glam", "festive", "romantic"],
                occasions=["wedding", "farewell", "party", "reception"],
                search_aliases=["eyeshadow", "eye shadow", "palette"],
            ),
            ProductTypeSpec(
                name="Highlighter",
                count=6,
                materials=["shimmer finish"],
                styles=["glam", "festive", "modern"],
                occasions=["party", "farewell", "wedding", "reception"],
                search_aliases=["highlighter", "glow"],
            ),
            ProductTypeSpec(
                name="Compact Powder",
                count=6,
                materials=["matte finish"],
                styles=["minimal", "classic"],
                occasions=["office_event", "farewell", "college_event", "party"],
                search_aliases=["compact", "powder"],
            ),
            ProductTypeSpec(
                name="Mascara",
                count=4,
                materials=["long-wear formula"],
                styles=["glam", "classic"],
                occasions=["farewell", "party", "date"],
                colors=["black", "brown"],
                search_aliases=["mascara"],
            ),
            ProductTypeSpec(
                name="Setting Spray",
                count=4,
                materials=["long-wear formula"],
                styles=["glam", "modern"],
                occasions=["wedding", "farewell", "party"],
                colors=["clear"],
                search_aliases=["setting spray", "makeup fixer"],
            ),
        ],
    ),

    # -----------------------------------------------------------------------
    # CLUTCH — 50
    # -----------------------------------------------------------------------
    CategorySpec(
        category=ProductCategory.CLUTCH,
        sku_prefix="CL",
        price_range_paise=(40000, 250000),
        zero_stock_count=2,
        inactive_count=1,
        product_types=[
            ProductTypeSpec(
                name="Box Clutch",
                count=10,
                materials=["metallic finish", "acrylic", "velvet"],
                styles=["elegant", "glam", "statement"],
                occasions=["farewell", "party", "wedding", "reception"],
                search_aliases=["clutch", "box clutch"],
            ),
            ProductTypeSpec(
                name="Beaded Clutch",
                count=10,
                materials=["beaded fabric"],
                styles=["statement", "festive", "glam"],
                occasions=["wedding", "sangeet", "party", "reception"],
                search_aliases=["clutch", "beaded clutch"],
            ),
            ProductTypeSpec(
                name="Metallic Clutch",
                count=10,
                materials=["metallic finish"],
                styles=["metallic", "modern", "glam"],
                occasions=["farewell", "party", "reception"],
                search_aliases=["clutch", "metallic clutch"],
            ),
            ProductTypeSpec(
                name="Potli Bag",
                count=10,
                materials=["brocade", "silk", "velvet"],
                styles=["traditional", "festive", "royal"],
                occasions=["wedding", "mehendi", "diwali", "sangeet"],
                search_aliases=["potli", "potli bag", "clutch"],
            ),
            ProductTypeSpec(
                name="Envelope Clutch",
                count=10,
                materials=["faux leather", "satin"],
                styles=["minimal", "modern", "elegant"],
                occasions=["farewell", "office_event", "date", "party"],
                search_aliases=["clutch", "envelope clutch", "evening bag"],
            ),
        ],
    ),

    # -----------------------------------------------------------------------
    # ACCESSORY — 50
    # -----------------------------------------------------------------------
    CategorySpec(
        category=ProductCategory.ACCESSORY,
        sku_prefix="AC",
        price_range_paise=(20000, 200000),
        zero_stock_count=2,
        inactive_count=1,
        product_types=[
            ProductTypeSpec(
                name="Hair Accessory",
                count=8,
                materials=["metal", "pearl", "resin"],
                styles=["elegant", "romantic", "festive"],
                occasions=["wedding", "farewell", "party", "sangeet"],
                search_aliases=["hair accessory", "hair accessories"],
            ),
            ProductTypeSpec(
                name="Decorative Hair Pins",
                count=7,
                materials=["metal", "pearl", "beaded"],
                styles=["minimal", "romantic", "elegant"],
                occasions=["farewell", "wedding", "date", "party"],
                search_aliases=["hair pins", "pins"],
            ),
            ProductTypeSpec(
                name="Fashion Belt",
                count=7,
                materials=["faux leather", "metal"],
                styles=["modern", "statement", "minimal"],
                occasions=["farewell", "party", "college_event", "casual"],
                search_aliases=["belt", "fashion belt"],
            ),
            ProductTypeSpec(
                name="Silk Scarf",
                count=7,
                materials=["silk blend", "satin"],
                styles=["classic", "elegant", "modern"],
                occasions=["office_event", "date", "casual", "farewell"],
                search_aliases=["scarf", "scarves"],
            ),
            ProductTypeSpec(
                name="Festive Stole",
                count=6,
                materials=["silk blend", "brocade"],
                styles=["traditional", "festive", "elegant"],
                occasions=["diwali", "festive", "wedding"],
                search_aliases=["stole", "dupatta"],
            ),
            ProductTypeSpec(
                name="Fashion Watch",
                count=6,
                materials=["stainless steel", "faux leather"],
                styles=["classic", "modern", "minimal"],
                occasions=["farewell", "office_event", "date", "college_event"],
                search_aliases=["watch", "fashion watch"],
            ),
            ProductTypeSpec(
                name="Statement Brooch",
                count=5,
                materials=["metal", "enamel", "cubic zirconia"],
                styles=["statement", "classic", "festive"],
                occasions=["wedding", "party", "formal_event"],
                search_aliases=["brooch", "pin"],
            ),
            ProductTypeSpec(
                name="Fashion Sunglasses",
                count=4,
                materials=["acetate", "metal"],
                styles=["modern", "glam", "casual"],
                occasions=["casual", "date", "college_event"],
                colors=["black", "brown", "gold", "silver"],
                search_aliases=["sunglasses", "shades"],
            ),
        ],
    ),
]


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

EXPECTED_COUNTS = {
    ProductCategory.OUTFIT: 220,
    ProductCategory.JEWELLERY: 120,
    ProductCategory.FOOTWEAR: 90,
    ProductCategory.MAKEUP: 70,
    ProductCategory.CLUTCH: 50,
    ProductCategory.ACCESSORY: 50,
}

EXPECTED_TOTAL = 600


def _validate_catalog_definition() -> None:
    actual_total = 0

    for spec in CATEGORY_SPECS:
        expected = EXPECTED_COUNTS[spec.category]
        actual = spec.count

        if actual != expected:
            raise RuntimeError(
                f"{spec.category.value} catalog count mismatch: "
                f"expected {expected}, got {actual}"
            )

        actual_total += actual

    if actual_total != EXPECTED_TOTAL:
        raise RuntimeError(
            f"Catalog total mismatch: expected {EXPECTED_TOTAL}, "
            f"got {actual_total}"
        )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _slug(value: str) -> str:
    value = value.strip().lower()
    value = value.replace("&", " and ")
    value = re.sub(r"[^a-z0-9]+", "_", value)
    return value.strip("_")


def _readable(value: str) -> str:
    return value.replace("_", " ").strip().title()


def _sample_unique(
    values: list[str],
    min_count: int,
    max_count: int,
) -> list[str]:
    if not values:
        return []

    min_count = max(0, min(min_count, len(values)))
    max_count = max(min_count, min(max_count, len(values)))

    count = RNG.randint(min_count, max_count)

    if count == 0:
        return []

    return RNG.sample(values, count)


def _random_price(
    minimum_paise: int,
    maximum_paise: int,
) -> int:
    """
    Return a whole-rupee price in paise.
    """

    minimum_rupees = minimum_paise // 100
    maximum_rupees = maximum_paise // 100

    rupees = RNG.randint(
        minimum_rupees,
        maximum_rupees,
    )

    # Make prices look retail-like instead of arbitrary.
    #
    # Examples:
    # 1499, 1999, 2499 etc.
    if rupees >= 500:
        base = max(100, (rupees // 100) * 100)
        endings = [49, 99]
        rupees = min(
            maximum_rupees,
            max(
                minimum_rupees,
                base + RNG.choice(endings),
            ),
        )

    return rupees * 100


def _image_url(
    category: ProductCategory,
    index: int,
) -> str:
    images = CATEGORY_IMAGE_URLS[category]

    return images[
        (index - 1) % len(images)
    ]


def _flag_positions(
    total: int,
    count: int,
    seed_label: str,
) -> set[int]:
    """
    Spread special demo products through the catalog instead of putting all
    out-of-stock products at the beginning.
    """

    if count <= 0:
        return set()

    local_rng = random.Random(
        f"{SEED}:{seed_label}"
    )

    return set(
        local_rng.sample(
            range(1, total + 1),
            min(count, total),
        )
    )


def _secondary_colors(
    category: ProductCategory,
    primary_color: str,
) -> list[str] | None:
    pool = [
        color
        for color in CATEGORY_COLORS[category]
        if color != primary_color
    ]

    values = _sample_unique(
        pool,
        0,
        2,
    )

    return values or None


def _build_style_tags(
    product_type: ProductTypeSpec,
) -> list[str]:
    """
    Store subtype/search aliases in style_tags so existing Product schema can
    support queries such as:
        saree
        heels
        earrings
        lehenga
        lipstick

    without a schema migration.
    """

    tags: list[str] = []

    subtype_slug = _slug(product_type.name)

    tags.append(subtype_slug)

    # Add useful words from the subtype.
    for token in subtype_slug.split("_"):
        if len(token) >= 3:
            tags.append(token)

    for alias in product_type.search_aliases:
        alias_slug = _slug(alias)

        tags.append(alias_slug)

        for token in alias_slug.split("_"):
            if len(token) >= 3:
                tags.append(token)

    tags.extend(
        _sample_unique(
            product_type.styles,
            2,
            min(4, len(product_type.styles)),
        )
    )

    # Preserve order while removing duplicates.
    return list(
        dict.fromkeys(tags)
    )


def _build_occasion_tags(
    product_type: ProductTypeSpec,
) -> list[str]:
    selected = _sample_unique(
        product_type.occasions,
        2,
        min(4, len(product_type.occasions)),
    )

    # Occasionally add one compatible broader occasion tag.
    if RNG.random() < 0.35:
        extra = RNG.choice(
            GLOBAL_OCCASIONS
        )

        if extra not in selected:
            selected.append(extra)

    return list(
        dict.fromkeys(selected)
    )


def _product_description(
    *,
    color: str,
    product_type: ProductTypeSpec,
    material: str,
    style_tags: list[str],
    occasion_tags: list[str],
) -> str:
    readable_color = _readable(color)

    readable_occasions = ", ".join(
        tag.replace("_", " ")
        for tag in occasion_tags[:3]
    )

    readable_styles = ", ".join(
        tag.replace("_", " ")
        for tag in style_tags
        if tag in GLOBAL_STYLES
    )

    if not readable_styles:
        readable_styles = (
            product_type.styles[0]
            if product_type.styles
            else "versatile"
        )

    aliases = ", ".join(
        product_type.search_aliases[:3]
    )

    alias_text = (
        f" Search-friendly for {aliases}."
        if aliases
        else ""
    )

    return (
        f"{readable_color} {product_type.name.lower()} "
        f"crafted in {material}. "
        f"Designed for {readable_styles} styling and suitable for "
        f"{readable_occasions} occasions."
        f"{alias_text}"
    )


# ---------------------------------------------------------------------------
# Product generation
# ---------------------------------------------------------------------------

def _build_products(
    spec: CategorySpec,
) -> list[Product]:
    products: list[Product] = []

    zero_stock_positions = _flag_positions(
        spec.count,
        spec.zero_stock_count,
        f"{spec.sku_prefix}:zero-stock",
    )

    inactive_positions = _flag_positions(
        spec.count,
        spec.inactive_count,
        f"{spec.sku_prefix}:inactive",
    )

    category_index = 0

    for product_type in spec.product_types:
        for _ in range(product_type.count):
            category_index += 1

            sku = (
                f"{spec.sku_prefix}"
                f"{category_index:03d}"
            )

            available_colors = (
                product_type.colors
                if product_type.colors
                else CATEGORY_COLORS[
                    spec.category
                ]
            )

            primary_color = RNG.choice(
                available_colors
            )

            material = RNG.choice(
                product_type.materials
            )

            style_tags = _build_style_tags(
                product_type
            )

            occasion_tags = (
                _build_occasion_tags(
                    product_type
                )
            )

            price_paise = _random_price(
                *spec.price_range_paise
            )

            stock_quantity = RNG.randint(
                3,
                24,
            )

            if (
                category_index
                in zero_stock_positions
            ):
                stock_quantity = 0

            is_active = (
                category_index
                not in inactive_positions
            )

            readable_color = _readable(
                primary_color
            )

            # Add a little naming variety while keeping product type obvious.
            name_prefixes = [
                "",
                "Classic ",
                "Elegant ",
                "Signature ",
                "Modern ",
                "Occasion ",
            ]

            prefix = RNG.choice(
                name_prefixes
            )

            name = (
                f"{readable_color} "
                f"{prefix}"
                f"{product_type.name}"
            ).strip()

            description = (
                _product_description(
                    color=primary_color,
                    product_type=product_type,
                    material=material,
                    style_tags=style_tags,
                    occasion_tags=occasion_tags,
                )
            )

            product = Product(
                sku=sku,
                name=name,
                category=spec.category,
                description=description,
                price_paise=price_paise,
                currency="INR",
                primary_color=primary_color,
                secondary_colors=(
                    _secondary_colors(
                        spec.category,
                        primary_color,
                    )
                ),
                style_tags=style_tags,
                occasion_tags=occasion_tags,
                material=material,
                stock_quantity=stock_quantity,
                image_url=_image_url(
                    spec.category,
                    category_index,
                ),
                is_active=is_active,
            )

            products.append(product)

    return products


# ---------------------------------------------------------------------------
# Seeding
# ---------------------------------------------------------------------------

def seed(
    db: Session,
) -> tuple[int, int, int]:
    """
    Insert missing synthetic products.

    Existing SKUs are preserved so rerunning the script does not unexpectedly
    rewrite prices / stock used by active carts.

    Existing products with an empty image_url get an image repaired.

    Returns:
        (
            inserted_count,
            updated_count,
            skipped_count,
        )
    """

    _validate_catalog_definition()

    inserted = 0
    updated = 0
    skipped = 0

    for spec in CATEGORY_SPECS:
        generated_products = (
            _build_products(spec)
        )

        for product in generated_products:
            existing = (
                db.query(Product)
                .filter(
                    Product.sku
                    == product.sku
                )
                .first()
            )

            if existing:
                changed = False

                # Repair missing image.
                if not existing.image_url:
                    existing.image_url = (
                        product.image_url
                    )
                    changed = True

                # Repair missing optional metadata only.
                # Existing values are not overwritten.
                if (
                    not existing.style_tags
                    and product.style_tags
                ):
                    existing.style_tags = (
                        product.style_tags
                    )
                    changed = True

                if (
                    not existing.occasion_tags
                    and product.occasion_tags
                ):
                    existing.occasion_tags = (
                        product.occasion_tags
                    )
                    changed = True

                if (
                    not existing.primary_color
                    and product.primary_color
                ):
                    existing.primary_color = (
                        product.primary_color
                    )
                    changed = True

                if (
                    not existing.material
                    and product.material
                ):
                    existing.material = (
                        product.material
                    )
                    changed = True

                if (
                    not existing.description
                    and product.description
                ):
                    existing.description = (
                        product.description
                    )
                    changed = True

                if changed:
                    db.add(existing)
                    updated += 1
                else:
                    skipped += 1

                continue

            db.add(product)
            inserted += 1

    db.commit()

    return (
        inserted,
        updated,
        skipped,
    )


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------

def _print_catalog_summary(
    db: Session,
) -> None:
    print()
    print("OccasionCart catalog summary")
    print("-" * 44)

    seeded_total = 0

    for spec in CATEGORY_SPECS:
        category_count = (
            db.query(Product)
            .filter(
                Product.category
                == spec.category
            )
            .count()
        )

        seeded_total += spec.count

        print(
            f"{spec.category.value:<12}"
            f" target={spec.count:<4}"
            f" db={category_count}"
        )

    total_db_products = (
        db.query(Product)
        .count()
    )

    print("-" * 44)
    print(
        f"Synthetic target: {seeded_total}"
    )
    print(
        f"All products in DB: {total_db_products}"
    )


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    if SessionLocal is None:
        raise RuntimeError(
            "DATABASE_URL is not configured. "
            "Set it in your .env file "
            "before seeding."
        )

    db = SessionLocal()

    try:
        inserted, updated, skipped = (
            seed(db)
        )

        print()
        print("Seed completed successfully.")
        print(
            f"Inserted: {inserted}"
        )
        print(
            f"Updated:  {updated}"
        )
        print(
            f"Skipped:  {skipped}"
        )

        _print_catalog_summary(db)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()