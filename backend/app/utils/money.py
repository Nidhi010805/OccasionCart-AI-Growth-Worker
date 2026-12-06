"""Safe money conversion helpers.

We store and calculate money as integer paise internally to avoid
floating-point precision problems. Rupee amounts are only used at the
input/display boundary and are converted via Decimal.
"""

from decimal import Decimal, InvalidOperation


def rupees_to_paise(rupees: Decimal | str | int | float) -> int:
    """Convert a rupee amount to integer paise.

    Examples:
        rupees_to_paise("100") -> 10000
        rupees_to_paise("4299") -> 429900
    """
    try:
        decimal_rupees = Decimal(str(rupees))
    except InvalidOperation as exc:
        raise ValueError(f"Invalid rupee amount: {rupees!r}") from exc

    paise = (decimal_rupees * 100).to_integral_value()
    return int(paise)


def paise_to_rupees(paise: int) -> Decimal:
    """Convert integer paise to a Decimal rupee amount.

    Examples:
        paise_to_rupees(10000) -> Decimal("100.00")
        paise_to_rupees(429900) -> Decimal("4299.00")
    """
    if not isinstance(paise, int):
        raise ValueError(f"paise must be an int, got {type(paise).__name__}")

    return (Decimal(paise) / 100).quantize(Decimal("0.01"))
