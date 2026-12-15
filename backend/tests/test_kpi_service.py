"""Unit tests for pure KPI calculation functions."""

import pytest

from app.services.kpi_service import (
    calculate_conversion_rate,
    calculate_cpa,
    calculate_cpc,
    calculate_ctr,
    calculate_roas,
    compute_kpis,
)


def test_standard_kpi_calculations() -> None:
    """Verify standard funnel KPI formulas against known values."""
    kpis = compute_kpis(
        impressions=10000,
        clicks=500,
        spend=1000.0,
        conversions=50,
        revenue=4000.0,
    )
    assert kpis.ctr == pytest.approx(5.0)
    assert kpis.cpc == pytest.approx(2.0)
    assert kpis.cpa == pytest.approx(20.0)
    assert kpis.conversion_rate == pytest.approx(10.0)
    assert kpis.roas == pytest.approx(4.0)


def test_division_by_zero_safety() -> None:
    """Ensure all KPI functions return 0.0 instead of raising ZeroDivisionError."""
    assert calculate_ctr(clicks=10, impressions=0) == 0.0
    assert calculate_cpc(spend=50.0, clicks=0) == 0.0
    assert calculate_cpa(spend=50.0, conversions=0) == 0.0
    assert calculate_conversion_rate(conversions=5, clicks=0) == 0.0
    assert calculate_roas(revenue=100.0, spend=0.0) == 0.0

    zero_kpis = compute_kpis(
        impressions=0,
        clicks=0,
        spend=0.0,
        conversions=0,
        revenue=0.0,
    )
    assert zero_kpis.ctr == 0.0
    assert zero_kpis.cpc == 0.0
    assert zero_kpis.cpa == 0.0
    assert zero_kpis.conversion_rate == 0.0
    assert zero_kpis.roas == 0.0
