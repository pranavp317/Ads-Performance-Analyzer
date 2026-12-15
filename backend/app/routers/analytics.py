"""Analytics endpoints: KPIs, campaigns, daily metrics, flags, and ML clusters."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.campaign import Campaign, DailyMetric
from app.schemas.campaign import (
    CampaignSummary,
    ClustersResponse,
    DailyMetricOut,
    DailyTrendPoint,
    FlaggedCampaignOut,
    FlagsResponse,
    PortfolioKpiResponse,
)
from app.services.clustering_service import cluster_campaigns
from app.services.flagging_service import CampaignFlagInput, evaluate_campaign_flags
from app.services.kpi_service import compute_kpis

router = APIRouter(tags=["Analytics"])


def _query_campaign_aggregates(
    db: Session,
    start_date: date | None = None,
    end_date: date | None = None,
    channel: str | None = None,
) -> list[CampaignSummary]:
    """Aggregate raw metrics per campaign and attach rule-based flags."""
    stmt = (
        select(
            Campaign.id,
            Campaign.name,
            Campaign.channel,
            func.coalesce(func.sum(DailyMetric.impressions), 0).label("impressions"),
            func.coalesce(func.sum(DailyMetric.clicks), 0).label("clicks"),
            func.coalesce(func.sum(DailyMetric.spend), 0.0).label("spend"),
            func.coalesce(func.sum(DailyMetric.conversions), 0).label("conversions"),
            func.coalesce(func.sum(DailyMetric.revenue), 0.0).label("revenue"),
        )
        .join(DailyMetric, Campaign.id == DailyMetric.campaign_id)
        .group_by(Campaign.id, Campaign.name, Campaign.channel)
        .order_by(func.sum(DailyMetric.spend).desc())
    )

    if start_date is not None:
        stmt = stmt.where(DailyMetric.date >= start_date)
    if end_date is not None:
        stmt = stmt.where(DailyMetric.date <= end_date)
    if channel:
        stmt = stmt.where(Campaign.channel == channel)

    rows = db.execute(stmt).all()
    if not rows:
        return []

    summaries: list[CampaignSummary] = []
    flag_inputs: list[CampaignFlagInput] = []

    for row in rows:
        kpis = compute_kpis(
            impressions=row.impressions,
            clicks=row.clicks,
            spend=row.spend,
            conversions=row.conversions,
            revenue=row.revenue,
        )
        flag_inputs.append(
            CampaignFlagInput(
                campaign_id=row.id,
                campaign_name=row.name,
                channel=row.channel,
                ctr=kpis.ctr,
                cpc=kpis.cpc,
                cpa=kpis.cpa,
                conversion_rate=kpis.conversion_rate,
                roas=kpis.roas,
                spend=kpis.spend,
                revenue=kpis.revenue,
                conversions=kpis.conversions,
            )
        )
        summaries.append(
            CampaignSummary(
                id=row.id,
                name=row.name,
                channel=row.channel,
                impressions=kpis.impressions,
                clicks=kpis.clicks,
                spend=kpis.spend,
                conversions=kpis.conversions,
                revenue=kpis.revenue,
                ctr=kpis.ctr,
                cpc=kpis.cpc,
                cpa=kpis.cpa,
                conversion_rate=kpis.conversion_rate,
                roas=kpis.roas,
            )
        )

    flag_report = evaluate_campaign_flags(flag_inputs)
    reasons_by_id = {
        fc.campaign_id: fc.reasons for fc in flag_report.flagged_campaigns
    }

    for summary in summaries:
        if summary.id in reasons_by_id:
            summary.is_flagged = True
            summary.flag_reasons = reasons_by_id[summary.id]

    return summaries


@router.get(
    "/campaigns",
    response_model=list[CampaignSummary],
    summary="List campaigns with aggregated KPIs and flag status",
)
def list_campaigns(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    channel: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[CampaignSummary]:
    """Return all campaigns matching optional date range and channel filters."""
    return _query_campaign_aggregates(
        db=db,
        start_date=start_date,
        end_date=end_date,
        channel=channel,
    )


@router.get(
    "/campaigns/{campaign_id}/metrics",
    response_model=list[DailyMetricOut],
    summary="Get daily metrics for a single campaign",
)
def get_campaign_metrics(
    campaign_id: str,
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[DailyMetricOut]:
    """Return chronological daily performance rows for a given campaign."""
    campaign = db.get(Campaign, campaign_id)
    if campaign is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Campaign '{campaign_id}' not found.",
        )

    stmt = (
        select(DailyMetric)
        .where(DailyMetric.campaign_id == campaign_id)
        .order_by(DailyMetric.date.asc())
    )
    if start_date is not None:
        stmt = stmt.where(DailyMetric.date >= start_date)
    if end_date is not None:
        stmt = stmt.where(DailyMetric.date <= end_date)

    rows = db.scalars(stmt).all()
    results: list[DailyMetricOut] = []
    for row in rows:
        kpis = compute_kpis(
            impressions=row.impressions,
            clicks=row.clicks,
            spend=row.spend,
            conversions=row.conversions,
            revenue=row.revenue,
        )
        results.append(
            DailyMetricOut(
                date=row.date,
                campaign_id=row.campaign_id,
                impressions=kpis.impressions,
                clicks=kpis.clicks,
                spend=kpis.spend,
                conversions=kpis.conversions,
                revenue=kpis.revenue,
                ctr=kpis.ctr,
                cpc=kpis.cpc,
                cpa=kpis.cpa,
                conversion_rate=kpis.conversion_rate,
                roas=kpis.roas,
            )
        )
    return results


@router.get(
    "/kpis",
    response_model=PortfolioKpiResponse,
    summary="Get overall portfolio KPIs and daily spend vs revenue trend",
)
def get_portfolio_kpis(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    channel: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> PortfolioKpiResponse:
    """Compute overall CTR, CPC, CPA, conversion rate, ROAS, and daily trend."""
    totals_stmt = (
        select(
            func.coalesce(func.sum(DailyMetric.impressions), 0).label("impressions"),
            func.coalesce(func.sum(DailyMetric.clicks), 0).label("clicks"),
            func.coalesce(func.sum(DailyMetric.spend), 0.0).label("spend"),
            func.coalesce(func.sum(DailyMetric.conversions), 0).label("conversions"),
            func.coalesce(func.sum(DailyMetric.revenue), 0.0).label("revenue"),
            func.count(func.distinct(Campaign.id)).label("campaign_count"),
        )
        .select_from(DailyMetric)
        .join(Campaign, Campaign.id == DailyMetric.campaign_id)
    )

    trend_stmt = (
        select(
            DailyMetric.date,
            func.coalesce(func.sum(DailyMetric.impressions), 0).label("impressions"),
            func.coalesce(func.sum(DailyMetric.clicks), 0).label("clicks"),
            func.coalesce(func.sum(DailyMetric.spend), 0.0).label("spend"),
            func.coalesce(func.sum(DailyMetric.conversions), 0).label("conversions"),
            func.coalesce(func.sum(DailyMetric.revenue), 0.0).label("revenue"),
        )
        .select_from(DailyMetric)
        .join(Campaign, Campaign.id == DailyMetric.campaign_id)
        .group_by(DailyMetric.date)
        .order_by(DailyMetric.date.asc())
    )

    if start_date is not None:
        totals_stmt = totals_stmt.where(DailyMetric.date >= start_date)
        trend_stmt = trend_stmt.where(DailyMetric.date >= start_date)
    if end_date is not None:
        totals_stmt = totals_stmt.where(DailyMetric.date <= end_date)
        trend_stmt = trend_stmt.where(DailyMetric.date <= end_date)
    if channel:
        totals_stmt = totals_stmt.where(Campaign.channel == channel)
        trend_stmt = trend_stmt.where(Campaign.channel == channel)

    totals = db.execute(totals_stmt).one()
    trend_rows = db.execute(trend_stmt).all()

    channels = list(
        db.scalars(select(Campaign.channel).distinct().order_by(Campaign.channel)).all()
    )

    kpis = compute_kpis(
        impressions=totals.impressions,
        clicks=totals.clicks,
        spend=totals.spend,
        conversions=totals.conversions,
        revenue=totals.revenue,
    )

    daily_trend = [
        DailyTrendPoint(
            date=row.date,
            impressions=int(row.impressions),
            clicks=int(row.clicks),
            spend=round(float(row.spend), 2),
            conversions=int(row.conversions),
            revenue=round(float(row.revenue), 2),
        )
        for row in trend_rows
    ]

    return PortfolioKpiResponse(
        impressions=kpis.impressions,
        clicks=kpis.clicks,
        spend=kpis.spend,
        conversions=kpis.conversions,
        revenue=kpis.revenue,
        ctr=kpis.ctr,
        cpc=kpis.cpc,
        cpa=kpis.cpa,
        conversion_rate=kpis.conversion_rate,
        roas=kpis.roas,
        campaign_count=int(totals.campaign_count or 0),
        channels=channels,
        daily_trend=daily_trend,
    )


@router.get(
    "/flags",
    response_model=FlagsResponse,
    summary="List underperforming campaigns and the rules they triggered",
)
def get_flagged_campaigns(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    channel: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> FlagsResponse:
    """Evaluate all campaigns against transparent underperformance thresholds."""
    summaries = _query_campaign_aggregates(
        db=db,
        start_date=start_date,
        end_date=end_date,
        channel=channel,
    )
    flag_inputs = [
        CampaignFlagInput(
            campaign_id=c.id,
            campaign_name=c.name,
            channel=c.channel,
            ctr=c.ctr,
            cpc=c.cpc,
            cpa=c.cpa,
            conversion_rate=c.conversion_rate,
            roas=c.roas,
            spend=c.spend,
            revenue=c.revenue,
            conversions=c.conversions,
        )
        for c in summaries
    ]
    report = evaluate_campaign_flags(flag_inputs)
    return FlagsResponse(
        portfolio_avg_cpa=report.portfolio_avg_cpa,
        cpa_threshold=report.cpa_threshold,
        ctr_bottom_20_threshold=report.ctr_bottom_20_threshold,
        roas_threshold=report.roas_threshold,
        flagged_campaigns=[
            FlaggedCampaignOut(
                campaign_id=fc.campaign_id,
                campaign_name=fc.campaign_name,
                channel=fc.channel,
                ctr=fc.ctr,
                cpc=fc.cpc,
                cpa=fc.cpa,
                conversion_rate=fc.conversion_rate,
                roas=fc.roas,
                spend=fc.spend,
                revenue=fc.revenue,
                reasons=fc.reasons,
            )
            for fc in report.flagged_campaigns
        ],
    )


@router.get(
    "/clusters",
    response_model=ClustersResponse,
    summary="Cluster campaigns by behavioral KPIs using KMeans",
)
def get_campaign_clusters(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    channel: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> ClustersResponse:
    """Group campaigns into behavioral segments using scikit-learn KMeans."""
    summaries = _query_campaign_aggregates(
        db=db,
        start_date=start_date,
        end_date=end_date,
        channel=channel,
    )
    return cluster_campaigns(summaries)
