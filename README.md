# Ads Performance Analyzer

A full-stack marketing analytics platform built as a client-ready solution for ingesting multi-channel ad campaign CSVs, computing core funnel KPIs, automatically flagging underperforming campaigns with transparent rules, and segmenting campaigns via K-Means clustering.

## Problem Statement

Performance marketing teams and solutions engineers frequently receive raw daily campaign exports from multiple ad platforms (Google Search, Meta, YouTube, LinkedIn, Display). Manually validating schemas, aggregating funnel ratios without averaging percentages, and spotting wasted ad spend across dozens of campaigns is error-prone and slow. **Ads Performance Analyzer** automates ingestion, validation, KPI computation, anomaly flagging, and behavioral segmentation in one self-contained web application.

## Features

- **Validated CSV Ingestion (`POST /upload`)**: Rejects missing columns, null cells, invalid dates, non-numeric values, and negative metrics with clear `422` error messages; idempotently upserts campaigns and daily metrics into PostgreSQL and writes audit logs to MongoDB.
- **Portfolio & Campaign KPIs (`GET /kpis`, `GET /campaigns`)**: Computes CTR, CPC, CPA, Conversion Rate, and ROAS from aggregated raw sums (division-by-zero safe) with date-range and channel filtering.
- **Transparent Underperformance Flagging (`GET /flags`)**: Flags campaigns breaching clear business thresholds (CPA > 1.5x portfolio average, ROAS < 1.0x break-even, bottom 20% CTR, or zero conversions with positive spend) and surfaces the exact trigger reasons.
- **ML Campaign Segmentation (`GET /clusters`)**: Standardizes campaign KPIs (`StandardScaler`) and groups campaigns into behavioral segments (`KMeans`) with human-readable business labels.
- **Client-Ready React Dashboard**: Drag-and-drop CSV upload, KPI summary cards, Spend vs. Revenue trend chart, ROAS bar chart, sortable campaign table with flagged-row highlights & hover tooltips, and an interactive ML cluster scatter plot.

## Architecture

```mermaid
flowchart LR
    U["User / Browser (React + TypeScript + Recharts)"] -->|HTTP / JSON / CSV| API["FastAPI Backend"]
    API -->|SQLAlchemy ORM| PG[("PostgreSQL\ncampaigns & daily_metrics")]
    API -->|PyMongo Audit Logs| MG[("MongoDB\nupload_logs")]
    API -->|StandardScaler + KMeans| ML["scikit-learn Clustering"]
```

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Service liveness check |
| `POST` | `/upload` | Validate & ingest CSV into PostgreSQL; log to MongoDB |
| `GET` | `/upload/logs` | Retrieve recent CSV upload audit logs from MongoDB |
| `GET` | `/campaigns` | List campaigns with aggregated KPIs & flag reasons |
| `GET` | `/campaigns/{id}/metrics` | Daily metrics for a single campaign (optional date filter) |
| `GET` | `/kpis` | Overall portfolio KPIs, channels, and daily trend series |
| `GET` | `/flags` | Underperforming campaigns and portfolio rule thresholds |
| `GET` | `/clusters` | K-Means campaign clusters and segment summaries |

Interactive Swagger documentation is available at `http://localhost:8000/docs`.

## Setup Steps

### Option 1: Docker Compose (Recommended)

```bash
cp .env.example .env
docker-compose up --build
```

- Frontend: `http://localhost:3000`
- Backend API & Swagger Docs: `http://localhost:8000/docs`
- Upload `data/sample_campaigns.csv` (2,700 rows across 30 campaigns over 90 days) on the **Upload CSV** tab.

### Option 2: Manual Local Setup

1. **Start PostgreSQL and MongoDB** locally and create a database named `ads_analyzer`.
2. **Backend**:
   ```bash
   cd backend
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   cp ../.env.example ../.env
   uvicorn app.main:app --reload --port 8000
   ```
3. **Frontend**:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
   Open `http://localhost:5173`.
4. **Run Unit Tests**:
   ```bash
   cd backend
   pytest -v
   ```
5. **Regenerate Synthetic Data** (optional):
   ```bash
   python scripts/generate_sample_data.py
   ```

## Screenshots

- **Dashboard**: KPI cards, Spend vs. Revenue trend line, ROAS bar chart, and sortable campaign table with flagged rows highlighted.
- **Upload CSV**: Drag-and-drop CSV uploader with inline validation feedback and MongoDB upload history.
- **ML Clusters**: Interactive CPA vs. ROAS scatter plot colored by K-Means segment.

*(Add screenshots to `docs/screenshots/` after running locally.)*

## Deployment Notes

- **Backend & PostgreSQL (Render or Railway)**:
  - Provision a managed PostgreSQL instance and set `DATABASE_URL`.
  - Provision a free MongoDB Atlas cluster and set `MONGO_URI`.
  - Deploy `backend/` using `backend/Dockerfile` or start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
  - Set `CORS_ORIGINS` to your deployed frontend URL.
- **Frontend (Vercel or Netlify)**:
  - Set root directory to `frontend/`, build command `npm run build`, output directory `dist`.
  - Set environment variable `VITE_API_BASE_URL` to your deployed backend URL.

## Design Decisions

- **PostgreSQL for metrics vs. MongoDB for upload logs**: Campaign metrics are relational, typed, and heavily aggregated by date range and channel—ideal for SQL indexes and `ON CONFLICT DO UPDATE` upserts. Upload audit logs are append-only event records with optional error payloads, fitting MongoDB cleanly.
- **Aggregating raw counts before computing ratios**: CTR, CPC, CPA, Conversion Rate, and ROAS are always calculated from summed `impressions`, `clicks`, `spend`, `conversions`, and `revenue` rather than averaging daily percentages, preventing Simpson's paradox and small-denominator skew.
- **Pure-function services layer**: KPI math and flagging rules live in stateless functions (`kpi_service.py`, `flagging_service.py`) decoupled from SQLAlchemy and FastAPI, making unit testing fast and deterministic.
- **Rule-based flags before ML**: Clients need explainable reasons (*why* a campaign was flagged) before trusting black-box scores; K-Means clustering complements the rules by revealing broader portfolio segments.
