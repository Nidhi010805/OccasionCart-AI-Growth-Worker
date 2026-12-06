from __future__ import annotations

import razorpay

from app.core.config import get_settings


class RazorpayConfigurationError(Exception):
    pass


class RazorpayOrderCreationError(Exception):
    pass


class RazorpaySignatureVerificationError(Exception):
    pass


def _get_client() -> razorpay.Client:
    settings = get_settings()

    if (
        not settings.razorpay_key_id
        or not settings.razorpay_key_secret
    ):
        raise RazorpayConfigurationError(
            "Razorpay Test Mode API keys are not configured."
        )

    return razorpay.Client(
        auth=(
            settings.razorpay_key_id,
            settings.razorpay_key_secret,
        )
    )


def get_public_key_id() -> str:
    settings = get_settings()

    if not settings.razorpay_key_id:
        raise RazorpayConfigurationError(
            "RAZORPAY_KEY_ID is not configured."
        )

    return settings.razorpay_key_id


def create_razorpay_order(
    *,
    amount_paise: int,
    receipt: str,
    notes: dict | None = None,
) -> dict:
    """
    Create an order using Razorpay Test Mode credentials.

    Amount must already be expressed in integer paise.
    """

    if amount_paise <= 0:
        raise RazorpayOrderCreationError(
            "Razorpay order amount must be greater than zero."
        )

    client = _get_client()

    payload = {
        "amount": int(amount_paise),
        "currency": "INR",
        "receipt": receipt,
        "notes": notes or {},
    }

    try:
        return client.order.create(
            data=payload,
        )

    except Exception as exc:
        raise RazorpayOrderCreationError(
            "Razorpay order creation failed."
        ) from exc


def verify_payment_signature(
    *,
    razorpay_order_id: str,
    razorpay_payment_id: str,
    razorpay_signature: str,
) -> None:
    """
    Verify Razorpay's checkout signature server-side.

    Raises RazorpaySignatureVerificationError on failure.
    """

    client = _get_client()

    try:
        client.utility.verify_payment_signature(
            {
                "razorpay_order_id": razorpay_order_id,
                "razorpay_payment_id": razorpay_payment_id,
                "razorpay_signature": razorpay_signature,
            }
        )

    except Exception as exc:
        raise RazorpaySignatureVerificationError(
            "Razorpay payment signature verification failed."
        ) from exc