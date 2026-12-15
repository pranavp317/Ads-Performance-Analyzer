import { useState } from "react";
import { BarChart3, Cpu, LayoutDashboard, UploadCloud } from "lucide-react";
import { DashboardPage } from "./pages/DashboardPage";
import { UploadPage } from "./pages/UploadPage";
import { ClustersPage } from "./pages/ClustersPage";

type Tab = "dashboard" | "upload" | "clusters";

export function App() {
  const [activeTab, setActiveTab] = useState<Tab>("dashboard");

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <span className="brand-badge">
            <BarChart3 size={18} />
          </span>
          <span>Ads Performance Analyzer</span>
        </div>

        <nav className="nav-tabs">
          <button
            type="button"
            className={`nav-tab ${activeTab === "dashboard" ? "active" : ""}`}
            onClick={() => setActiveTab("dashboard")}
          >
            <LayoutDashboard size={16} />
            Dashboard
          </button>
          <button
            type="button"
            className={`nav-tab ${activeTab === "upload" ? "active" : ""}`}
            onClick={() => setActiveTab("upload")}
          >
            <UploadCloud size={16} />
            Upload CSV
          </button>
          <button
            type="button"
            className={`nav-tab ${activeTab === "clusters" ? "active" : ""}`}
            onClick={() => setActiveTab("clusters")}
          >
            <Cpu size={16} />
            ML Clusters
          </button>
        </nav>
      </header>

      <main className="main-content">
        {activeTab === "dashboard" && (
          <DashboardPage onNavigateUpload={() => setActiveTab("upload")} />
        )}
        {activeTab === "upload" && (
          <UploadPage onUploadSuccess={() => setActiveTab("dashboard")} />
        )}
        {activeTab === "clusters" && <ClustersPage />}
      </main>
    </div>
  );
}

export default App;
