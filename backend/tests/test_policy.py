"""Unit tests for deterministic commerce policies."""

from app.models.product import Product, ProductCategory
from app.services.policy_service import (
    PolicyViolationCode,
    validate_budget,
    validate_product_availability,
)


def _product(
    *,
    stock_quantity: int = 5,
    is_active: bool = True,
) -> Product:
    return Product(
        sku="POLICY-TEST",
        name="Policy Test Product",
        category=ProductCategory.JEWELLERY,
        description="Policy test product.",
        price_paise=100000,
        currency="INR",
        primary_color="gold",
        secondary_colors=[],
        style_tags=["royal"],
        occasion_tags=["wedding"],
        material="test",
        stock_quantity=stock_quantity,
        image_url=None,
        is_active=is_active,
    )


def test_budget_policy_accepts_valid_total() -> None:
    result = validate_budget(
        budget_paise=1000000,
        proposed_total_paise=900000,
    )

    assert result.valid is True
    assert result.violations == []


def test_budget_policy_rejects_exceeded_total() -> None:
    result = validate_budget(
        budget_paise=1000000,
        proposed_total_paise=1200000,
    )

    assert result.valid is False

    violation = result.violations[0]

    assert violation.code == PolicyViolationCode.BUDGET_EXCEEDED

    assert (
        violation.details["exceeded_by_paise"]
        == 200000
    )


def test_product_availability_accepts_valid_product() -> None:
    product = _product(
        stock_quantity=5,
        is_active=True,
    )

    result = validate_product_availability(
        product=product,
        quantity=2,
    )

    assert result.valid is True


def test_inactive_product_is_rejected() -> None:
    product = _product(
        is_active=False,
    )

    result = validate_product_availability(
        product=product,
        quantity=1,
    )

    assert result.valid is False

    codes = {
        violation.code
        for violation in result.violations
    }

    assert (
        PolicyViolationCode.PRODUCT_INACTIVE
        in codes
    )


def test_insufficient_stock_is_rejected() -> None:
    product = _product(
        stock_quantity=2,
    )

    result = validate_product_availability(
        product=product,
        quantity=3,
    )

    assert result.valid is False

    codes = {
        violation.code
        for violation in result.violations
    }

    assert (
        PolicyViolationCode.INSUFFICIENT_STOCK
        in codes
    )


def test_zero_quantity_is_rejected() -> None:
    product = _product()

    result = validate_product_availability(
        product=product,
        quantity=0,
    )

    assert result.valid is False

    codes = {
        violation.code
        for violation in result.violations
    }

    assert (
        PolicyViolationCode.INVALID_QUANTITY
        in codes
    )