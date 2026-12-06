from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from app.models.product import Product


class PolicyViolationCode(str, Enum):
    INVALID_QUANTITY = "INVALID_QUANTITY"
    PRODUCT_INACTIVE = "PRODUCT_INACTIVE"
    INSUFFICIENT_STOCK = "INSUFFICIENT_STOCK"
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"


@dataclass
class PolicyViolation:
    code: PolicyViolationCode
    message: str
    details: dict = field(default_factory=dict)


@dataclass
class PolicyResult:
    valid: bool
    violations: list[PolicyViolation] = field(default_factory=list)


class PolicyViolationError(Exception):
    """Raised when a commerce policy blocks an attempted action."""

    def __init__(self, result: PolicyResult):
        self.result = result

        message = (
            result.violations[0].message
            if result.violations
            else "Commerce policy validation failed."
        )

        super().__init__(message)


def validate_quantity(
    quantity: int,
) -> PolicyResult:
    violations: list[PolicyViolation] = []

    if quantity <= 0:
        violations.append(
            PolicyViolation(
                code=PolicyViolationCode.INVALID_QUANTITY,
                message="Quantity must be greater than zero.",
                details={
                    "quantity": quantity,
                },
            )
        )

    return PolicyResult(
        valid=not violations,
        violations=violations,
    )


def validate_product_availability(
    product: Product,
    quantity: int,
) -> PolicyResult:
    violations: list[PolicyViolation] = []

    if not product.is_active:
        violations.append(
            PolicyViolation(
                code=PolicyViolationCode.PRODUCT_INACTIVE,
                message="Product is not currently active.",
                details={
                    "product_id": str(product.id),
                    "sku": product.sku,
                },
            )
        )

    if quantity <= 0:
        violations.append(
            PolicyViolation(
                code=PolicyViolationCode.INVALID_QUANTITY,
                message="Quantity must be greater than zero.",
                details={
                    "quantity": quantity,
                },
            )
        )

    if product.stock_quantity < quantity:
        violations.append(
            PolicyViolation(
                code=PolicyViolationCode.INSUFFICIENT_STOCK,
                message="Requested quantity exceeds available stock.",
                details={
                    "product_id": str(product.id),
                    "requested_quantity": quantity,
                    "available_quantity": product.stock_quantity,
                },
            )
        )

    return PolicyResult(
        valid=not violations,
        violations=violations,
    )


def validate_budget(
    budget_paise: int,
    proposed_total_paise: int,
) -> PolicyResult:
    violations: list[PolicyViolation] = []

    if proposed_total_paise > budget_paise:
        violations.append(
            PolicyViolation(
                code=PolicyViolationCode.BUDGET_EXCEEDED,
                message="Cart would exceed the shopping session budget.",
                details={
                    "budget_paise": budget_paise,
                    "proposed_total_paise": proposed_total_paise,
                    "exceeded_by_paise": (
                        proposed_total_paise - budget_paise
                    ),
                },
            )
        )

    return PolicyResult(
        valid=not violations,
        violations=violations,
    )


def validate_cart_mutation(
    *,
    product: Product,
    quantity: int,
    budget_paise: int,
    proposed_total_paise: int,
) -> PolicyResult:
    violations: list[PolicyViolation] = []

    availability = validate_product_availability(
        product=product,
        quantity=quantity,
    )

    violations.extend(
        availability.violations
    )

    budget = validate_budget(
        budget_paise=budget_paise,
        proposed_total_paise=proposed_total_paise,
    )

    violations.extend(
        budget.violations
    )

    return PolicyResult(
        valid=not violations,
        violations=violations,
    )


def enforce_policy(
    result: PolicyResult,
) -> None:
    if not result.valid:
        raise PolicyViolationError(result)