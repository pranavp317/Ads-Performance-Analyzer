import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CampaignSummary } from "../api/client";

interface RoasBarChartProps {
  campaigns: CampaignSummary[];
}

export function RoasBarChart({ campaigns }: RoasBarChartProps) {
  const topCampaigns = [...campaigns]
    .sort((a, b) => b.roas - a.roas)
    .slice(0, 15)
    .map((c) => ({
      name: c.name.length > 20 ? `${c.name.slice(0, 18)}…` : c.name,
      fullName: c.name,
      roas: Number(c.roas.toFixed(2)),
      isFlagged: c.is_flagged,
    }));

  return (
    <div className="card">
      <div className="card-title">
        <span>ROAS by Campaign (Top 15)</span>
      </div>
      <div style={{ width: "100%", height: 300 }}>
        <ResponsiveContainer>
          <BarChart
            data={topCampaigns}
            margin={{ top: 8, right: 16, left: 0, bottom: 48 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis
              dataKey="name"
              angle={-30}
              textAnchor="end"
              interval={0}
              tick={{ fontSize: 10 }}
            />
            <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `${v}x`} />
            <Tooltip
              formatter={(value: number) => [`${value}x`, "ROAS"]}
              labelFormatter={(_, payload) =>
                payload?.[0]?.payload?.fullName || ""
              }
            />
            <ReferenceLine y={1} stroke="#c5221f" strokeDasharray="4 4" />
            <Bar dataKey="roas" radius={[4, 4, 0, 0]}>
              {topCampaigns.map((entry, idx) => (
                <Cell
                  key={`cell-${idx}`}
                  fill={entry.isFlagged ? "#ea4335" : "#1a73e8"}
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
