import { useMemo, useState } from "react";
import { AlertTriangle, ArrowUpDown, CheckCircle2 } from "lucide-react";
import { CampaignSummary } from "../api/client";

interface CampaignTableProps {
  campaigns: CampaignSummary[];
}

type SortKey =
  | "name"
  | "channel"
  | "spend"
  | "revenue"
  | "ctr"
  | "cpc"
  | "cpa"
  | "conversion_rate"
  | "roas";

export function CampaignTable({ campaigns }: CampaignTableProps) {
  const [sortKey, setSortKey] = useState<SortKey>("spend");
  const [sortAsc, setSortAsc] = useState(false);

  const sorted = useMemo(() => {
    const copy = [...campaigns];
    copy.sort((a, b) => {
      const valA = a[sortKey];
      const valB = b[sortKey];
      if (typeof valA === "string" && typeof valB === "string") {
        return sortAsc ? valA.localeCompare(valB) : valB.localeCompare(valA);
      }
      return sortAsc
        ? Number(valA) - Number(valB)
        : Number(valB) - Number(valA);
    });
    return copy;
  }, [campaigns, sortKey, sortAsc]);

  const handleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortAsc(!sortAsc);
    } else {
      setSortKey(key);
      setSortAsc(false);
    }
  };

  const renderHeader = (label: string, key: SortKey) => (
    <th onClick={() => handleSort(key)}>
      <span style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
        {label}
        <ArrowUpDown size={12} />
      </span>
    </th>
  );

  return (
    <div className="card">
      <div className="card-title">
        <span>Campaign Performance ({campaigns.length})</span>
        <span style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>
          Hover over a Flagged badge to inspect trigger rules
        </span>
      </div>
      <div className="table-wrapper">
        <table>
          <thead>
            <tr>
              {renderHeader("Campaign", "name")}
              {renderHeader("Channel", "channel")}
              {renderHeader("Spend", "spend")}
              {renderHeader("Revenue", "revenue")}
              {renderHeader("CTR", "ctr")}
              {renderHeader("CPC", "cpc")}
              {renderHeader("CPA", "cpa")}
              {renderHeader("Conv. Rate", "conversion_rate")}
              {renderHeader("ROAS", "roas")}
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((c) => (
              <tr key={c.id} className={c.is_flagged ? "flagged-row" : undefined}>
                <td>
                  <strong>{c.name}</strong>
                  <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
                    {c.id}
                  </div>
                </td>
                <td>
                  <span className="badge badge-neutral">{c.channel}</span>
                </td>
                <td>${c.spend.toLocaleString()}</td>
                <td>${c.revenue.toLocaleString()}</td>
                <td>{c.ctr.toFixed(2)}%</td>
                <td>${c.cpc.toFixed(2)}</td>
                <td>${c.cpa.toFixed(2)}</td>
                <td>{c.conversion_rate.toFixed(2)}%</td>
                <td>
                  <strong>{c.roas.toFixed(2)}x</strong>
                </td>
                <td>
                  {c.is_flagged ? (
                    <div className="tooltip-host">
                      <span className="badge badge-danger">
                        <AlertTriangle size={12} />
                        Flagged
                      </span>
                      <div className="tooltip-box">
                        <strong>Underperformance Reasons:</strong>
                        <ul style={{ margin: "6px 0 0", paddingLeft: 16 }}>
                          {c.flag_reasons.map((reason, idx) => (
                            <li key={idx}>{reason}</li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  ) : (
                    <span className="badge badge-success">
                      <CheckCircle2 size={12} />
                      Healthy
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
