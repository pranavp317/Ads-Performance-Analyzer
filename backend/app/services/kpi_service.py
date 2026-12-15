"""Pure, division-by-zero-safe KPI calculation functions."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ComputedKpis:
    """Immutable container for computed advertising KPIs."""

    impressions: int
    clicks: int
    spend: float
    conversions: int
    revenue: float
    ctr: float
    cpc: float
    cpa: float
    conversion_rate: float
    roas: float


def calculate_ctr(clicks: int, impressions: int) -> float:
    """Calculate Click-Through Rate as a percentage: (clicks / impressions) * 100."""
    if impressions <= 0:
        return 0.0
    return round((clicks / impressions) * 100.0, 4)


def calculate_cpc(spend: float, clicks: int) -> float:
    """Calculate Cost Per Click: spend / clicks."""
    if clicks <= 0:
        return 0.0
    return round(spend / clicks, 4)


def calculate_cpa(spend: float, conversions: int) -> float:
    """Calculate Cost Per Acquisition: spend / conversions."""
    if conversions <= 0:
        return 0.0
    return round(spend / conversions, 4)


def calculate_conversion_rate(conversions: int, clicks: int) -> float:
    """Calculate Conversion Rate as a percentage: (conversions / clicks) * 100."""
    if clicks <= 0:
        return 0.0
    return round((conversions / clicks) * 100.0, 4)


def calculate_roas(revenue: float, spend: float) -> float:
    """Calculate Return On Ad Spend multiplier: revenue / spend."""
    if spend <= 0:
        return 0.0
    return round(revenue / spend, 4)


def compute_kpis(
    impressions: int,
    clicks: int,
    spend: float,
    conversions: int,
    revenue: float,
) -> ComputedKpis:
    """Compute all portfolio/campaign KPIs from raw funnel totals."""
    return ComputedKpis(
        impressions=int(impressions),
        clicks=int(clicks),
        spend=round(float(spend), 2),
        conversions=int(conversions),
        revenue=round(float(revenue), 2),
        ctr=calculate_ctr(clicks, impressions),
        cpc=calculate_cpc(spend, clicks),
        cpa=calculate_cpa(spend, conversions),
        conversion_rate=calculate_conversion_rate(conversions, clicks),
        roas=calculate_roas(revenue, spend),
    )
