export interface DailyTrendPoint {
  date: string;
  impressions: number;
  clicks: number;
  spend: number;
  conversions: number;
  revenue: number;
}

export interface PortfolioKpiResponse {
  impressions: number;
  clicks: number;
  spend: number;
  conversions: number;
  revenue: number;
  ctr: number;
  cpc: number;
  cpa: number;
  conversion_rate: number;
  roas: number;
  campaign_count: number;
  channels: string[];
  daily_trend: DailyTrendPoint[];
}

export interface CampaignSummary {
  id: string;
  name: string;
  channel: string;
  impressions: number;
  clicks: number;
  spend: number;
  conversions: number;
  revenue: number;
  ctr: number;
  cpc: number;
  cpa: number;
  conversion_rate: number;
  roas: number;
  is_flagged: boolean;
  flag_reasons: string[];
}

export interface ClusterSummary {
  cluster_id: number;
  label: string;
  description: string;
  campaign_count: number;
  avg_roas: number;
  avg_cpa: number;
  avg_ctr: number;
}

export interface ClusterPoint {
  campaign_id: string;
  campaign_name: string;
  channel: string;
  cluster_id: number;
  cluster_label: string;
  ctr: number;
  cpa: number;
  roas: number;
  conversion_rate: number;
  spend: number;
}

export interface ClustersResponse {
  clusters: ClusterSummary[];
  campaigns: ClusterPoint[];
}

export interface UploadResponse {
  filename: string;
  rows_processed: number;
  campaigns_upserted: number;
  status: string;
}

export interface UploadLog {
  filename: string;
  row_count: number;
  status: string;
  error_message?: string | null;
  uploaded_at: string;
}

export interface AnalyticsFilters {
  start_date?: string;
  end_date?: string;
  channel?: string;
}

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") || "http://localhost:8000";

function buildQuery(filters: AnalyticsFilters): string {
  const params = new URLSearchParams();
  if (filters.start_date) params.set("start_date", filters.start_date);
  if (filters.end_date) params.set("end_date", filters.end_date);
  if (filters.channel) params.set("channel", filters.channel);
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}

async function handleJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `Request failed with status ${res.status}`;
    try {
      const body = await res.json();
      if (body?.detail) detail = String(body.detail);
    } catch {
      // keep fallback detail
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export async function fetchKpis(
  filters: AnalyticsFilters
): Promise<PortfolioKpiResponse> {
  const res = await fetch(`${API_BASE_URL}/kpis${buildQuery(filters)}`);
  return handleJson<PortfolioKpiResponse>(res);
}

export async function fetchCampaigns(
  filters: AnalyticsFilters
): Promise<CampaignSummary[]> {
  const res = await fetch(`${API_BASE_URL}/campaigns${buildQuery(filters)}`);
  return handleJson<CampaignSummary[]>(res);
}

export async function fetchClusters(
  filters: AnalyticsFilters
): Promise<ClustersResponse> {
  const res = await fetch(`${API_BASE_URL}/clusters${buildQuery(filters)}`);
  return handleJson<ClustersResponse>(res);
}

export async function uploadCsvFile(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);
  const res = await fetch(`${API_BASE_URL}/upload`, {
    method: "POST",
    body: formData,
  });
  return handleJson<UploadResponse>(res);
}

export async function fetchUploadLogs(): Promise<UploadLog[]> {
  const res = await fetch(`${API_BASE_URL}/upload/logs`);
  return handleJson<UploadLog[]>(res);
}
