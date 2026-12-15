"""Transparent, rule-based underperformance flagging service."""

from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class CampaignFlagInput:
    """Aggregated campaign metrics passed into the flagging engine."""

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
    conversions: int


@dataclass(frozen=True)
class FlaggedCampaignResult:
    """Single flagged campaign with human-readable rule explanations."""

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


@dataclass(frozen=True)
class FlagEvaluationReport:
    """Complete flagging report with portfolio benchmarks."""

    portfolio_avg_cpa: float
    cpa_threshold: float
    ctr_bottom_20_threshold: float
    roas_threshold: float
    flagged_campaigns: list[FlaggedCampaignResult]


def _percentile(values: list[float], pct: float) -> float:
    """Compute linear-interpolated percentile without external dependencies."""
    if not values:
        return 0.0
    sorted_vals = sorted(values)
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    rank = (len(sorted_vals) - 1) * (pct / 100.0)
    low = int(rank)
    high = min(low + 1, len(sorted_vals) - 1)
    weight = rank - low
    return sorted_vals[low] * (1.0 - weight) + sorted_vals[high] * weight


def evaluate_campaign_flags(
    campaigns: Sequence[CampaignFlagInput],
    cpa_multiplier: float = 1.5,
    roas_min: float = 1.0,
    ctr_percentile: float = 20.0,
) -> FlagEvaluationReport:
    """Evaluate underperforming campaigns using transparent portfolio rules.

    Rules:
        1. High CPA: Campaign CPA > cpa_multiplier * portfolio average CPA
           (or 0 conversions despite positive spend).
        2. Unprofitable ROAS: Campaign ROAS < roas_min (default 1.0x break-even).
        3. Bottom-20% CTR: Campaign CTR <= 20th percentile of all campaigns.
    """
    if not campaigns:
        return FlagEvaluationReport(
            portfolio_avg_cpa=0.0,
            cpa_threshold=0.0,
            ctr_bottom_20_threshold=0.0,
            roas_threshold=roas_min,
            flagged_campaigns=[],
        )

    total_spend = sum(c.spend for c in campaigns)
    total_conversions = sum(c.conversions for c in campaigns)
    portfolio_avg_cpa = (
        round(total_spend / total_conversions, 4) if total_conversions > 0 else 0.0
    )
    cpa_threshold = round(portfolio_avg_cpa * cpa_multiplier, 4)

    ctr_values = [c.ctr for c in campaigns]
    ctr_cutoff = round(_percentile(ctr_values, ctr_percentile), 4)

    flagged: list[FlaggedCampaignResult] = []
    for c in campaigns:
        reasons: list[str] = []

        if c.conversions == 0 and c.spend > 0:
            reasons.append(
                f"Zero conversions recorded despite ${c.spend:,.2f} in ad spend."
            )
        elif cpa_threshold > 0 and c.cpa > cpa_threshold:
            reasons.append(
                f"CPA (${c.cpa:.2f}) exceeds {cpa_multiplier}x portfolio average "
                f"(${cpa_threshold:.2f})."
            )

        if c.spend > 0 and c.roas < roas_min:
            reasons.append(
                f"ROAS ({c.roas:.2f}x) is below {roas_min:.2f}x break-even."
            )

        if len(campaigns) >= 5 and c.ctr <= ctr_cutoff:
            reasons.append(
                f"CTR ({c.ctr:.2f}%) is in the bottom 20% "
                f"(<= {ctr_cutoff:.2f}%)."
            )

        if reasons:
            flagged.append(
                FlaggedCampaignResult(
                    campaign_id=c.campaign_id,
                    campaign_name=c.campaign_name,
                    channel=c.channel,
                    ctr=c.ctr,
                    cpc=c.cpc,
                    cpa=c.cpa,
                    conversion_rate=c.conversion_rate,
                    roas=c.roas,
                    spend=c.spend,
                    revenue=c.revenue,
                    reasons=reasons,
                )
            )

    return FlagEvaluationReport(
        portfolio_avg_cpa=portfolio_avg_cpa,
        cpa_threshold=cpa_threshold,
        ctr_bottom_20_threshold=ctr_cutoff,
        roas_threshold=roas_min,
        flagged_campaigns=flagged,
    )
