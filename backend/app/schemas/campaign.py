"""Pydantic schemas for API responses and validation."""

from datetime import date
from pydantic import BaseModel, ConfigDict


class KpiMetrics(BaseModel):
    """Computed digital advertising KPIs."""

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


class DailyMetricOut(KpiMetrics):
    """Daily metric row with derived KPIs."""

    date: date
    campaign_id: str

    model_config = ConfigDict(from_attributes=True)


class DailyTrendPoint(BaseModel):
    """Aggregated daily spend and revenue point for trend charts."""

    date: date
    impressions: int
    clicks: int
    spend: float
    conversions: int
    revenue: float


class PortfolioKpiResponse(KpiMetrics):
    """Overall KPI summary plus daily trend and available channels."""

    campaign_count: int
    channels: list[str]
    daily_trend: list[DailyTrendPoint]


class CampaignSummary(KpiMetrics):
    """Aggregated campaign performance with optional underperformance flags."""

    id: str
    name: str
    channel: str
    is_flagged: bool = False
    flag_reasons: list[str] = []


class FlaggedCampaignOut(BaseModel):
    """Underperforming campaign with transparent rule-based reasons."""

    campaign_id: str
    campaign_name: str
    channel: str
    ctr: float
    cpc: float
    cpa: float
    conversion_rate: float
    roas: float
    spend: float
    revenue: float
    reasons: list[str]


class FlagsResponse(BaseModel):
    """Flagged campaigns plus the portfolio benchmarks used to evaluate them."""

    portfolio_avg_cpa: float
    cpa_threshold: float
    ctr_bottom_20_threshold: float
    roas_threshold: float
    flagged_campaigns: list[FlaggedCampaignOut]


class ClusterPoint(BaseModel):
    """Single campaign assigned to an ML cluster."""

    campaign_id: str
    campaign_name: str
    channel: str
    cluster_id: int
    cluster_label: str
    ctr: float
    cpa: float
    roas: float
    conversion_rate: float
    spend: float


class ClusterSummary(BaseModel):
    """High-level description of a behavioral cluster."""

    cluster_id: int
    label: str
    description: str
    campaign_count: int
    avg_roas: float
    avg_cpa: float
    avg_ctr: float


class ClustersResponse(BaseModel):
    """ML clustering output for all campaigns."""

    clusters: list[ClusterSummary]
    campaigns: list[ClusterPoint]


class UploadResponse(BaseModel):
    """Summary returned after a successful CSV upload."""

    filename: str
    rows_processed: int
    campaigns_upserted: int
    status: str


class UploadLogOut(BaseModel):
    """Audit log entry stored in MongoDB."""

    filename: str
    row_count: int
    status: str
    error_message: str | None = None
    uploaded_at: str
