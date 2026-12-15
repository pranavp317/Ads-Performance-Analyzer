"""ML clustering service using scikit-learn StandardScaler + KMeans."""

from typing import Sequence

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from app.schemas.campaign import (
    CampaignSummary,
    ClusterPoint,
    ClustersResponse,
    ClusterSummary,
)


FEATURE_COLUMNS = ["ctr", "cpa", "roas", "conversion_rate"]


def _name_clusters(df: pd.DataFrame) -> dict[int, tuple[str, str]]:
    """Assign human-readable business labels and descriptions to cluster IDs.

    Ranks clusters by mean ROAS and mean CTR so labels stay meaningful
    regardless of which numeric ID KMeans assigns.
    """
    grouped = (
        df.groupby("cluster_id")[["roas", "cpa", "ctr", "conversion_rate"]]
        .mean()
        .reset_index()
    )

    if len(grouped) == 1:
        cid = int(grouped.iloc[0]["cluster_id"])
        return {
            cid: (
                "Portfolio Baseline",
                "All active campaigns grouped into a single baseline segment.",
            )
        }

    # Sort descending by ROAS to identify top performers vs inefficient spenders
    by_roas = grouped.sort_values("roas", ascending=False).reset_index(drop=True)
    labels: dict[int, tuple[str, str]] = {}

    top_id = int(by_roas.iloc[0]["cluster_id"])
    labels[top_id] = (
        "High-ROAS Winners",
        "Strong return on ad spend and conversion efficiency; candidates for budget scaling.",
    )

    if len(by_roas) == 2:
        low_id = int(by_roas.iloc[1]["cluster_id"])
        labels[low_id] = (
            "Optimization Needed",
            "Lower ROAS and higher acquisition cost; review targeting, bids, or creatives.",
        )
        return labels

    bottom_id = int(by_roas.iloc[-1]["cluster_id"])
    mid_id = int(by_roas.iloc[1]["cluster_id"])

    mid_row = by_roas.iloc[1]
    bot_row = by_roas.iloc[-1]

    if bot_row["ctr"] < mid_row["ctr"]:
        labels[bottom_id] = (
            "Low-Engagement / Creative Fatigue",
            "Low click-through rate and weak return; refresh ad creatives and audience hooks.",
        )
        labels[mid_id] = (
            "Steady / High-CPA Watchlist",
            "Moderate engagement with elevated acquisition cost; tighten bidding and landing pages.",
        )
    else:
        labels[bottom_id] = (
            "High-Spend / Low-ROAS",
            "Generating clicks but converting below break-even; audit funnel drop-off and bids.",
        )
        labels[mid_id] = (
            "Core Steady Performers",
            "Balanced CTR and sustainable unit economics; maintain and test incremental gains.",
        )

    return labels


def cluster_campaigns(
    campaigns: Sequence[CampaignSummary],
    n_clusters: int = 3,
) -> ClustersResponse:
    """Cluster campaigns by CTR, CPA, ROAS, and conversion rate using KMeans."""
    if not campaigns:
        return ClustersResponse(clusters=[], campaigns=[])

    df = pd.DataFrame(
        [
            {
                "campaign_id": c.id,
                "campaign_name": c.name,
                "channel": c.channel,
                "ctr": c.ctr,
                "cpa": c.cpa,
                "roas": c.roas,
                "conversion_rate": c.conversion_rate,
                "spend": c.spend,
            }
            for c in campaigns
        ]
    )

    effective_k = min(n_clusters, len(df))
    if effective_k < 2:
        df["cluster_id"] = 0
    else:
        scaler = StandardScaler()
        scaled_features = scaler.fit_transform(df[FEATURE_COLUMNS])
        model = KMeans(n_clusters=effective_k, random_state=42, n_init=10)
        df["cluster_id"] = model.fit_predict(scaled_features)

    label_map = _name_clusters(df)

    cluster_summaries: list[ClusterSummary] = []
    for cid, group in df.groupby("cluster_id"):
        cid_int = int(cid)
        label, description = label_map[cid_int]
        cluster_summaries.append(
            ClusterSummary(
                cluster_id=cid_int,
                label=label,
                description=description,
                campaign_count=int(len(group)),
                avg_roas=round(float(group["roas"].mean()), 2),
                avg_cpa=round(float(group["cpa"].mean()), 2),
                avg_ctr=round(float(group["ctr"].mean()), 2),
            )
        )

    cluster_summaries.sort(key=lambda item: item.avg_roas, reverse=True)

    campaign_points = [
        ClusterPoint(
            campaign_id=row["campaign_id"],
            campaign_name=row["campaign_name"],
            channel=row["channel"],
            cluster_id=int(row["cluster_id"]),
            cluster_label=label_map[int(row["cluster_id"])][0],
            ctr=round(float(row["ctr"]), 2),
            cpa=round(float(row["cpa"]), 2),
            roas=round(float(row["roas"]), 2),
            conversion_rate=round(float(row["conversion_rate"]), 2),
            spend=round(float(row["spend"]), 2),
        )
        for row in df.to_dict(orient="records")
    ]

    return ClustersResponse(
        clusters=cluster_summaries,
        campaigns=campaign_points,
    )
