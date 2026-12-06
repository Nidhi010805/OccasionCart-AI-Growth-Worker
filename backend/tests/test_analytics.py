"""Tests for merchant analytics endpoints."""

from fastapi.testclient import TestClient


def test_analytics_overview_returns_200(
    client: TestClient,
) -> None:
    response = client.get(
        "/api/v1/analytics/overview"
    )

    assert response.status_code == 200

    body = response.json()

    assert "overview" in body
    assert "recent_orders" in body
    assert "recent_sessions" in body
    assert "category_performance" in body


def test_analytics_overview_has_expected_metrics(
    client: TestClient,
) -> None:
    response = client.get(
        "/api/v1/analytics/overview"
    )

    assert response.status_code == 200

    overview = response.json()["overview"]

    expected_fields = {
        "total_sessions",
        "total_carts",
        "total_orders",
        "paid_orders",
        "total_revenue_paise",
        "average_order_value_paise",
        "checkout_conversion_rate",
        "checkout_blocked_count",
        "recovery_required_count",
        "payment_failed_count",
    }

    assert expected_fields.issubset(
        overview.keys()
    )


def test_empty_analytics_values_are_valid(
    client: TestClient,
) -> None:
    response = client.get(
        "/api/v1/analytics/overview"
    )

    assert response.status_code == 200

    overview = response.json()["overview"]

    assert overview["total_sessions"] >= 0
    assert overview["total_carts"] >= 0
    assert overview["total_orders"] >= 0
    assert overview["paid_orders"] >= 0

    assert (
        overview["total_revenue_paise"]
        >= 0
    )

    assert (
        overview["average_order_value_paise"]
        >= 0
    )

    assert (
        0
        <= overview["checkout_conversion_rate"]
        <= 100
    )


def test_recent_limit_validation(
    client: TestClient,
) -> None:
    response = client.get(
        "/api/v1/analytics/overview"
        "?recent_limit=100"
    )

    assert response.status_code == 422