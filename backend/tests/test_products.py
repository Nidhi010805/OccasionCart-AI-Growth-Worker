"""Tests for the product catalog endpoints."""

import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.product import Product, ProductCategory


def _make_product(db: Session, **overrides) -> Product:
    """Insert and return a single test product with sensible defaults."""
    defaults = dict(
        sku=f"TST{uuid.uuid4().hex[:8].upper()}",
        name="Test Product",
        category=ProductCategory.JEWELLERY,
        description="A test product.",
        price_paise=10000,
        currency="INR",
        primary_color="gold",
        secondary_colors=["silver"],
        style_tags=["royal"],
        occasion_tags=["wedding"],
        material="kundan",
        stock_quantity=5,
        image_url=None,
        is_active=True,
    )
    defaults.update(overrides)
    product = Product(**defaults)
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def _seed_catalog(db: Session) -> dict[str, Product]:
    """Seed a small, deterministic catalog covering every filter dimension."""
    return {
        "cheap_gold_wedding": _make_product(
            db,
            sku="TST-CHEAP-GOLD",
            name="Cheap Gold Necklace",
            category=ProductCategory.JEWELLERY,
            price_paise=50000,
            primary_color="gold",
            style_tags=["royal"],
            occasion_tags=["wedding"],
            stock_quantity=10,
            is_active=True,
        ),
        "expensive_silver_party": _make_product(
            db,
            sku="TST-EXPENSIVE-SILVER",
            name="Expensive Silver Bracelet",
            category=ProductCategory.JEWELLERY,
            price_paise=900000,
            primary_color="silver",
            style_tags=["modern"],
            occasion_tags=["party"],
            stock_quantity=0,
            is_active=True,
        ),
        "footwear": _make_product(
            db,
            sku="TST-FOOTWEAR",
            name="Test Heels",
            category=ProductCategory.FOOTWEAR,
            price_paise=200000,
            primary_color="black",
            style_tags=["formal"],
            occasion_tags=["office_event"],
            stock_quantity=5,
            is_active=True,
        ),
        "inactive": _make_product(
            db,
            sku="TST-INACTIVE",
            name="Inactive Clutch",
            category=ProductCategory.CLUTCH,
            price_paise=150000,
            primary_color="pink",
            style_tags=["glam"],
            occasion_tags=["party"],
            stock_quantity=5,
            is_active=False,
        ),
    }


# ---------------------------------------------------------------------------
# Product list
# ---------------------------------------------------------------------------


def test_list_products_returns_200_and_structured_response(
    client: TestClient, db_session: Session
) -> None:
    _seed_catalog(db_session)
    response = client.get("/api/v1/products")
    assert response.status_code == 200
    body = response.json()
    assert "items" in body
    assert "total" in body
    assert "limit" in body
    assert "offset" in body
    assert isinstance(body["items"], list)
    assert body["total"] >= 4


# ---------------------------------------------------------------------------
# Product detail
# ---------------------------------------------------------------------------


def test_get_product_by_valid_id(client: TestClient, db_session: Session) -> None:
    catalog = _seed_catalog(db_session)
    product = catalog["cheap_gold_wedding"]
    response = client.get(f"/api/v1/products/{product.id}")
    assert response.status_code == 200
    body = response.json()
    assert body["sku"] == product.sku
    assert body["name"] == product.name


def test_get_product_by_missing_id_returns_404(client: TestClient) -> None:
    missing_id = uuid.uuid4()
    response = client.get(f"/api/v1/products/{missing_id}")
    assert response.status_code == 404
    body = response.json()
    assert body["detail"]["error"]["code"] == "PRODUCT_NOT_FOUND"


def test_get_product_by_sku(client: TestClient, db_session: Session) -> None:
    catalog = _seed_catalog(db_session)
    product = catalog["footwear"]
    response = client.get(f"/api/v1/products/sku/{product.sku}")
    assert response.status_code == 200
    assert response.json()["sku"] == product.sku


def test_get_product_by_missing_sku_returns_404(client: TestClient) -> None:
    response = client.get("/api/v1/products/sku/DOES-NOT-EXIST")
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Filters
# ---------------------------------------------------------------------------


def test_category_filter_returns_only_that_category(
    client: TestClient, db_session: Session
) -> None:
    _seed_catalog(db_session)
    response = client.get("/api/v1/products/search?category=JEWELLERY")
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) >= 1
    assert all(item["category"] == "JEWELLERY" for item in items)


def test_max_price_filter(client: TestClient, db_session: Session) -> None:
    _seed_catalog(db_session)
    response = client.get("/api/v1/products/search?max_price_paise=600000")
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) >= 1
    assert all(item["price_paise"] <= 600000 for item in items)


def test_min_price_filter(client: TestClient, db_session: Session) -> None:
    _seed_catalog(db_session)
    response = client.get("/api/v1/products/search?min_price_paise=300000")
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) >= 1
    assert all(item["price_paise"] >= 300000 for item in items)


def test_in_stock_filter(client: TestClient, db_session: Session) -> None:
    _seed_catalog(db_session)
    response = client.get("/api/v1/products/search?in_stock=true")
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) >= 1
    assert all(item["stock_quantity"] > 0 for item in items)


def test_active_filter(client: TestClient, db_session: Session) -> None:
    _seed_catalog(db_session)
    response = client.get("/api/v1/products/search?is_active=false")
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) >= 1
    assert all(item["is_active"] is False for item in items)


def test_occasion_filter(client: TestClient, db_session: Session) -> None:
    _seed_catalog(db_session)
    response = client.get("/api/v1/products/search?occasion=wedding")
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) >= 1
    assert all("wedding" in item["occasion_tags"] for item in items)


def test_style_filter(client: TestClient, db_session: Session) -> None:
    _seed_catalog(db_session)
    response = client.get("/api/v1/products/search?style=royal")
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) >= 1
    assert all("royal" in item["style_tags"] for item in items)


def test_color_filter(client: TestClient, db_session: Session) -> None:
    _seed_catalog(db_session)
    response = client.get("/api/v1/products/search?primary_color=gold")
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) >= 1
    assert all(item["primary_color"] == "gold" for item in items)


def test_query_search(client: TestClient, db_session: Session) -> None:
    _seed_catalog(db_session)
    response = client.get("/api/v1/products/search?query=Cheap Gold")
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) >= 1
    assert any("Cheap Gold" in item["name"] for item in items)


def test_pagination(client: TestClient, db_session: Session) -> None:
    _seed_catalog(db_session)
    response = client.get("/api/v1/products/search?limit=2&offset=0")
    assert response.status_code == 200
    body = response.json()
    assert body["limit"] == 2
    assert body["offset"] == 0
    assert len(body["items"]) <= 2


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def test_invalid_category_returns_validation_error(client: TestClient) -> None:
    response = client.get("/api/v1/products/search?category=NOT_A_CATEGORY")
    assert response.status_code == 422


def test_invalid_price_range_returns_validation_error(client: TestClient) -> None:
    response = client.get("/api/v1/products/search?min_price_paise=1000&max_price_paise=100")
    assert response.status_code == 422
    body = response.json()
    assert body["detail"]["error"]["code"] == "INVALID_PRICE_RANGE"