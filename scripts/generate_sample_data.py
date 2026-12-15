"""Generate realistic synthetic digital marketing campaign data.

Creates 90 days of daily performance metrics across 30 campaigns on multiple
advertising channels, with a subset of campaigns deliberately configured to
underperform (low CTR, high CPA, or ROAS < 1.0) so flagging and ML clustering
produce meaningful, realistic results.
"""

from __future__ import annotations

import csv
import math
import random
from datetime import date, timedelta
from pathlib import Path


CHANNELS = ["Google Search", "Meta Ads", "YouTube", "LinkedIn Ads", "Display"]

CAMPAIGN_TEMPLATES = [
    ("CMP-001", "Brand Search - Core", "Google Search", "star"),
    ("CMP-002", "Non-Brand Search - SaaS", "Google Search", "healthy"),
    ("CMP-003", "Competitor Keywords - US", "Google Search", "underperform_cpa"),
    ("CMP-004", "Shopping - Best Sellers", "Google Search", "star"),
    ("CMP-005", "Search - Enterprise Leads", "Google Search", "healthy"),
    ("CMP-006", "Search - Broad Match Test", "Google Search", "underperform_roas"),
    ("CMP-007", "Meta - Lookalike 1% Purchasers", "Meta Ads", "star"),
    ("CMP-008", "Meta - Retargeting 7D", "Meta Ads", "star"),
    ("CMP-009", "Meta - Cold Interest Tech", "Meta Ads", "healthy"),
    ("CMP-010", "Meta - Broad Video Awareness", "Meta Ads", "underperform_ctr"),
    ("CMP-011", "Meta - Carousel Promo Q4", "Meta Ads", "healthy"),
    ("CMP-012", "Meta - Stale Creative Test", "Meta Ads", "underperform_roas"),
    ("CMP-013", "YouTube - Product Demo", "YouTube", "healthy"),
    ("CMP-014", "YouTube - Founder Story", "YouTube", "underperform_ctr"),
    ("CMP-015", "YouTube - Retargeting Bumpers", "YouTube", "healthy"),
    ("CMP-016", "YouTube - Unskippable Broad", "YouTube", "underperform_cpa"),
    ("CMP-017", "YouTube - Customer Case Study", "YouTube", "healthy"),
    ("CMP-018", "YouTube - High Frequency Prospecting", "YouTube", "underperform_roas"),
    ("CMP-019", "LinkedIn - VP Engineering ABM", "LinkedIn Ads", "healthy"),
    ("CMP-020", "LinkedIn - Whitepaper Download", "LinkedIn Ads", "underperform_cpa"),
    ("CMP-021", "LinkedIn - Retargeting Demo", "LinkedIn Ads", "star"),
    ("CMP-022", "LinkedIn - InMail Cold Outreach", "LinkedIn Ads", "underperform_ctr"),
    ("CMP-023", "LinkedIn - Webinar Signups", "LinkedIn Ads", "healthy"),
    ("CMP-024", "LinkedIn - Job Title Broad", "LinkedIn Ads", "healthy"),
    ("CMP-025", "Display - Dynamic Retargeting", "Display", "healthy"),
    ("CMP-026", "Display - Programmatic Banner", "Display", "underperform_ctr"),
    ("CMP-027", "Display - Publisher Direct", "Display", "healthy"),
    ("CMP-028", "Display - Mobile App Placements", "Display", "underperform_roas"),
    ("CMP-029", "Display - Contextual Finance", "Display", "healthy"),
    ("CMP-030", "Display - High-Intent Cart Abandon", "Display", "star"),
]

PROFILE_PARAMS = {
    "star": {
        "impr": (18000, 38000),
        "ctr": (0.038, 0.065),
        "cpc": (0.85, 1.60),
        "cvr": (0.055, 0.095),
        "aov": (120.0, 210.0),
    },
    "healthy": {
        "impr": (12000, 28000),
        "ctr": (0.020, 0.036),
        "cpc": (1.10, 2.20),
        "cvr": (0.030, 0.055),
        "aov": (85.0, 145.0),
    },
    "underperform_cpa": {
        "impr": (10000, 22000),
        "ctr": (0.018, 0.028),
        "cpc": (3.20, 5.40),
        "cvr": (0.010, 0.018),
        "aov": (75.0, 115.0),
    },
    "underperform_roas": {
        "impr": (14000, 30000),
        "ctr": (0.016, 0.026),
        "cpc": (2.10, 3.50),
        "cvr": (0.012, 0.020),
        "aov": (38.0, 65.0),
    },
    "underperform_ctr": {
        "impr": (25000, 55000),
        "ctr": (0.003, 0.007),
        "cpc": (1.40, 2.40),
        "cvr": (0.018, 0.030),
        "aov": (65.0, 105.0),
    },
}


def generate_dataset(
    output_path: Path,
    num_days: int = 90,
    seed: int = 42,
) -> int:
    """Generate synthetic campaign CSV and return total rows written."""
    rng = random.Random(seed)
    end_date = date(2025, 3, 31)
    start_date = end_date - timedelta(days=num_days - 1)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    rows_written = 0

    fieldnames = [
        "campaign_id",
        "campaign_name",
        "channel",
        "date",
        "impressions",
        "clicks",
        "spend",
        "conversions",
        "revenue",
    ]

    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for day_idx in range(num_days):
            current_date = start_date + timedelta(days=day_idx)
            # Mild weekly seasonality: weekdays slightly higher volume
            weekday_factor = 1.12 if current_date.weekday() < 5 else 0.85
            # Slight upward trend across the quarter
            trend_factor = 1.0 + 0.12 * math.sin(day_idx / 14.0)

            for cid, cname, channel, profile in CAMPAIGN_TEMPLATES:
                params = PROFILE_PARAMS[profile]
                base_impr = rng.randint(*params["impr"])
                impressions = max(100, int(base_impr * weekday_factor * trend_factor))

                ctr = rng.uniform(*params["ctr"])
                clicks = max(1, min(impressions, int(round(impressions * ctr))))

                cpc = rng.uniform(*params["cpc"])
                spend = round(clicks * cpc, 2)

                cvr = rng.uniform(*params["cvr"])
                conversions = max(0, min(clicks, int(round(clicks * cvr))))

                aov = rng.uniform(*params["aov"])
                revenue = round(conversions * aov * rng.uniform(0.9, 1.1), 2)

                writer.writerow(
                    {
                        "campaign_id": cid,
                        "campaign_name": cname,
                        "channel": channel,
                        "date": current_date.isoformat(),
                        "impressions": impressions,
                        "clicks": clicks,
                        "spend": spend,
                        "conversions": conversions,
                        "revenue": revenue,
                    }
                )
                rows_written += 1

    return rows_written


if __name__ == "__main__":
    target = Path(__file__).resolve().parent.parent / "data" / "sample_campaigns.csv"
    count = generate_dataset(target)
    print(f"Generated {count} rows at {target}")
