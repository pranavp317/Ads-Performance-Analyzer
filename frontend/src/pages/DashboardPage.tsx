import { useCallback, useEffect, useState } from "react";
import { RotateCcw, Upload } from "lucide-react";
import {
  AnalyticsFilters,
  CampaignSummary,
  fetchCampaigns,
  fetchKpis,
  PortfolioKpiResponse,
} from "../api/client";
import { KpiCards } from "../components/KpiCards";
import { TrendChart } from "../components/TrendChart";
import { RoasBarChart } from "../components/RoasBarChart";
import { CampaignTable } from "../components/CampaignTable";

interface DashboardPageProps {
  onNavigateUpload: () => void;
}

export function DashboardPage({ onNavigateUpload }: DashboardPageProps) {
  const [filters, setFilters] = useState<AnalyticsFilters>({});
  const [kpis, setKpis] = useState<PortfolioKpiResponse | null>(null);
  const [campaigns, setCampaigns] = useState<CampaignSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async (activeFilters: AnalyticsFilters) => {
    setLoading(true);
    setError(null);
    try {
      const [kpiRes, campRes] = await Promise.all([
        fetchKpis(activeFilters),
        fetchCampaigns(activeFilters),
      ]);
      setKpis(kpiRes);
      setCampaigns(campRes);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData(filters);
  }, [filters, loadData]);

  const flaggedCount = campaigns.filter((c) => c.is_flagged).length;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Campaign Performance Dashboard</h1>
          <p className="page-subtitle">
            Portfolio KPIs, daily spend-to-revenue pacing, and automated anomaly flags
          </p>
        </div>

        <div className="filters-bar">
          <div className="filter-group">
            <label htmlFor="start-date">Start Date</label>
            <input
              id="start-date"
              type="date"
              value={filters.start_date || ""}
              onChange={(e) =>
                setFilters((prev) => ({
                  ...prev,
                  start_date: e.target.value || undefined,
                }))
              }
            />
          </div>
          <div className="filter-group">
            <label htmlFor="end-date">End Date</label>
            <input
              id="end-date"
              type="date"
              value={filters.end_date || ""}
              onChange={(e) =>
                setFilters((prev) => ({
                  ...prev,
                  end_date: e.target.value || undefined,
                }))
              }
            />
          </div>
          <div className="filter-group">
            <label htmlFor="channel-filter">Channel</label>
            <select
              id="channel-filter"
              value={filters.channel || ""}
              onChange={(e) =>
                setFilters((prev) => ({
                  ...prev,
                  channel: e.target.value || undefined,
                }))
              }
            >
              <option value="">All Channels</option>
              {(kpis?.channels || []).map((ch) => (
                <option key={ch} value={ch}>
                  {ch}
                </option>
              ))}
            </select>
          </div>
          <button
            className="btn"
            type="button"
            onClick={() => setFilters({})}
            title="Reset filters"
          >
            <RotateCcw size={14} />
            Reset
          </button>
        </div>
      </div>

      {error && (
        <div className="alert alert-error">
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="state-box">Loading campaign analytics...</div>
      ) : !kpis || campaigns.length === 0 ? (
        <div className="state-box">
          <h3 style={{ marginTop: 0, color: "var(--text)" }}>
            No campaign data found
          </h3>
          <p>
            Upload <code>data/sample_campaigns.csv</code> or your own campaign CSV to
            populate KPIs and flag underperforming campaigns.
          </p>
          <button
            className="btn btn-primary"
            type="button"
            onClick={onNavigateUpload}
          >
            <Upload size={16} />
            Go to CSV Upload
          </button>
        </div>
      ) : (
        <>
          <KpiCards data={kpis} flaggedCount={flaggedCount} />
          <div className="charts-grid">
            <TrendChart data={kpis.daily_trend} />
            <RoasBarChart campaigns={campaigns} />
          </div>
          <CampaignTable campaigns={campaigns} />
        </>
      )}
    </div>
  );
}
