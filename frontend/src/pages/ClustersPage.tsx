import { useEffect, useState } from "react";
import { ClustersResponse, fetchClusters } from "../api/client";
import { ClusterScatterPlot } from "../components/ClusterScatterPlot";

export function ClustersPage() {
  const [data, setData] = useState<ClustersResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    fetchClusters({})
      .then((res) => {
        if (active) setData(res);
      })
      .catch((err) => {
        if (active) {
          setError(err instanceof Error ? err.message : "Failed to load clusters.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">ML Campaign Clustering</h1>
          <p className="page-subtitle">
            K-Means segmentation on standardized CTR, CPA, ROAS, and Conversion Rate
          </p>
        </div>
      </div>

      {error && (
        <div className="alert alert-error">
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="state-box">Running K-Means clustering...</div>
      ) : !data || data.campaigns.length === 0 ? (
        <div className="state-box">
          Upload campaign data first to generate behavioral clusters.
        </div>
      ) : (
        <>
          <div className="cluster-cards">
            {data.clusters.map((cluster) => (
              <div className="kpi-card" key={cluster.cluster_id}>
                <div className="kpi-label">
                  Segment ({cluster.campaign_count} campaigns)
                </div>
                <div className="kpi-value" style={{ fontSize: "1.15rem" }}>
                  {cluster.label}
                </div>
                <p
                  style={{
                    fontSize: "0.85rem",
                    color: "var(--text-muted)",
                    margin: "8px 0",
                  }}
                >
                  {cluster.description}
                </p>
                <div style={{ fontSize: "0.82rem", fontWeight: 600 }}>
                  Avg ROAS: {cluster.avg_roas}x | Avg CPA: ${cluster.avg_cpa} | Avg CTR:{" "}
                  {cluster.avg_ctr}%
                </div>
              </div>
            ))}
          </div>

          <ClusterScatterPlot
            clusters={data.clusters}
            campaigns={data.campaigns}
          />
        </>
      )}
    </div>
  );
}
