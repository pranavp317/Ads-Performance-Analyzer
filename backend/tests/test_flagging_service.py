"""Unit tests for rule-based underperformance flagging."""

from app.services.flagging_service import CampaignFlagInput, evaluate_campaign_flags


def _make_campaign(
    cid: str,
    ctr: float = 3.0,
    cpa: float = 20.0,
    roas: float = 3.5,
    spend: float = 1000.0,
    revenue: float = 3500.0,
    conversions: int = 50,
) -> CampaignFlagInput:
    return CampaignFlagInput(
        campaign_id=cid,
        campaign_name=f"Campaign {cid}",
        channel="Google Search",
        ctr=ctr,
        cpc=1.5,
        cpa=cpa,
        conversion_rate=4.0,
        roas=roas,
        spend=spend,
        revenue=revenue,
        conversions=conversions,
    )


def test_flags_high_cpa_low_roas_and_bottom_ctr() -> None:
    """Verify all three underperformance rules trigger accurately."""
    campaigns = [
        _make_campaign("C1", ctr=4.5, cpa=15.0, roas=4.5, spend=1500.0, conversions=100),
        _make_campaign("C2", ctr=3.8, cpa=18.0, roas=3.8, spend=1800.0, conversions=100),
        _make_campaign("C3", ctr=3.2, cpa=20.0, roas=3.0, spend=2000.0, conversions=100),
        _make_campaign("C4", ctr=2.8, cpa=22.0, roas=2.5, spend=2200.0, conversions=100),
        # Deliberately bad campaign: bottom 20% CTR, CPA > 1.5x avg, ROAS < 1.0
        _make_campaign("BAD", ctr=0.4, cpa=120.0, roas=0.6, spend=2400.0, revenue=1440.0, conversions=20),
    ]

    report = evaluate_campaign_flags(campaigns)
    flagged_ids = {fc.campaign_id: fc.reasons for fc in report.flagged_campaigns}

    assert "BAD" in flagged_ids
    assert len(flagged_ids["BAD"]) == 3
    assert "C1" not in flagged_ids
    assert "C2" not in flagged_ids


def test_flags_zero_conversion_campaign_with_spend() -> None:
    """Campaigns spending budget with zero conversions are always flagged."""
    campaigns = [
        _make_campaign("GOOD", ctr=3.5, cpa=20.0, roas=3.0, spend=1000.0, conversions=50),
        _make_campaign("ZERO", ctr=2.5, cpa=0.0, roas=0.0, spend=500.0, revenue=0.0, conversions=0),
    ]

    report = evaluate_campaign_flags(campaigns)
    assert len(report.flagged_campaigns) == 1
    assert report.flagged_campaigns[0].campaign_id == "ZERO"
    assert "Zero conversions" in report.flagged_campaigns[0].reasons[0]
