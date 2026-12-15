import {
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";
import { ClusterPoint, ClusterSummary } from "../api/client";

interface ClusterScatterPlotProps {
  clusters: ClusterSummary[];
  campaigns: ClusterPoint[];
}

const CLUSTER_COLORS = ["#1a73e8", "#137333", "#ea4335", "#f9ab00"];

export function ClusterScatterPlot({
  clusters,
  campaigns,
}: ClusterScatterPlotProps) {
  return (
    <div className="card">
      <div className="card-title">
        <span>Campaign Segmentation: CPA vs. ROAS (K-Means)</span>
      </div>
      <div style={{ width: "100%", height: 380 }}>
        <ResponsiveContainer>
          <ScatterChart margin={{ top: 16, right: 24, bottom: 16, left: 8 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis
              type="number"
              dataKey="cpa"
              name="CPA"
              unit="$"
              tick={{ fontSize: 11 }}
              label={{ value: "CPA ($)", position: "insideBottom", offset: -8 }}
            />
            <YAxis
              type="number"
              dataKey="roas"
              name="ROAS"
              unit="x"
              tick={{ fontSize: 11 }}
              label={{ value: "ROAS (x)", angle: -90, position: "insideLeft" }}
            />
            <ZAxis type="number" dataKey="spend" range={[60, 420]} name="Spend" />
            <Tooltip
              cursor={{ strokeDasharray: "3 3" }}
              content={({ active, payload }) => {
                if (!active || !payload?.length) return null;
                const pt = payload[0].payload as ClusterPoint;
                return (
                  <div
                    style={{
                      background: "#0f172a",
                      color: "#fff",
                      padding: "10px 12px",
                      borderRadius: 8,
                      fontSize: "0.82rem",
                    }}
                  >
                    <div>
                      <strong>{pt.campaign_name}</strong> ({pt.channel})
                    </div>
                    <div>Cluster: {pt.cluster_label}</div>
                    <div>
                      ROAS: {pt.roas}x | CPA: ${pt.cpa} | CTR: {pt.ctr}%
                    </div>
                  </div>
                );
              }}
            />
            <Legend />
            {clusters.map((cluster, idx) => {
              const points = campaigns.filter(
                (c) => c.cluster_id === cluster.cluster_id
              );
              return (
                <Scatter
                  key={cluster.cluster_id}
                  name={cluster.label}
                  data={points}
                  fill={CLUSTER_COLORS[idx % CLUSTER_COLORS.length]}
                />
              );
            })}
          </ScatterChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
