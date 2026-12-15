import { PortfolioKpiResponse } from "../api/client";

interface KpiCardsProps {
  data: PortfolioKpiResponse;
  flaggedCount: number;
}

const currency = (val: number) =>
  new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 2,
  }).format(val);

export function KpiCards({ data, flaggedCount }: KpiCardsProps) {
  const cards = [
    {
      label: "Total Spend",
      value: currency(data.spend),
      sub: `${data.campaign_count} active campaigns`,
    },
    {
      label: "Total Revenue",
      value: currency(data.revenue),
      sub: `${data.conversions.toLocaleString()} conversions`,
    },
    {
      label: "Portfolio ROAS",
      value: `${data.roas.toFixed(2)}x`,
      sub: data.roas >= 1 ? "Above break-even" : "Below break-even",
    },
    {
      label: "CTR",
      value: `${data.ctr.toFixed(2)}%`,
      sub: `${data.clicks.toLocaleString()} clicks`,
    },
    {
      label: "Avg CPC",
      value: currency(data.cpc),
      sub: `Conv. Rate: ${data.conversion_rate.toFixed(2)}%`,
    },
    {
      label: "Avg CPA",
      value: currency(data.cpa),
      sub: `${flaggedCount} campaign(s) flagged`,
    },
  ];

  return (
    <div className="kpi-grid">
      {cards.map((card) => (
        <div className="kpi-card" key={card.label}>
          <div className="kpi-label">{card.label}</div>
          <div className="kpi-value">{card.value}</div>
          <div className="kpi-sub">{card.sub}</div>
        </div>
      ))}
    </div>
  );
}
