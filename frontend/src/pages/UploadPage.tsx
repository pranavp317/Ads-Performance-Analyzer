import { DragEvent, useCallback, useEffect, useRef, useState } from "react";
import { AlertCircle, CheckCircle2, FileSpreadsheet, UploadCloud } from "lucide-react";
import {
  fetchUploadLogs,
  UploadLog,
  uploadCsvFile,
  UploadResponse,
} from "../api/client";

interface UploadPageProps {
  onUploadSuccess: () => void;
}

export function UploadPage({ onUploadSuccess }: UploadPageProps) {
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<UploadResponse | null>(null);
  const [logs, setLogs] = useState<UploadLog[]>([]);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const loadLogs = useCallback(async () => {
    try {
      const data = await fetchUploadLogs();
      setLogs(data);
    } catch {
      // Mongo logs are non-blocking
    }
  }, []);

  useEffect(() => {
    loadLogs();
  }, [loadLogs]);

  const handleFile = async (file: File) => {
    setError(null);
    setResult(null);
    setUploading(true);
    try {
      const res = await uploadCsvFile(file);
      setResult(res);
      await loadLogs();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
      await loadLogs();
    } finally {
      setUploading(false);
    }
  };

  const onDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) {
      void handleFile(file);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Upload Campaign Data</h1>
          <p className="page-subtitle">
            Upload a CSV with{" "}
            <code>
              campaign_id, campaign_name, channel, date, impressions, clicks, spend,
              conversions, revenue
            </code>
          </p>
        </div>
      </div>

      <div className="card">
        <div
          className={`dropzone ${dragging ? "dragging" : ""}`}
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          onClick={() => fileInputRef.current?.click()}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv"
            style={{ display: "none" }}
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) void handleFile(file);
            }}
          />
          <UploadCloud size={40} color="var(--primary)" />
          <h3 style={{ margin: "12px 0 6px" }}>
            {uploading
              ? "Validating and ingesting CSV..."
              : "Drag & drop your campaign CSV here"}
          </h3>
          <p style={{ margin: 0, color: "var(--text-muted)", fontSize: "0.9rem" }}>
            or click to browse from your computer
          </p>
        </div>

        {error && (
          <div className="alert alert-error">
            <AlertCircle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
            <div>
              <strong>Validation Error:</strong> {error}
            </div>
          </div>
        )}

        {result && (
          <div className="alert alert-success">
            <CheckCircle2 size={18} style={{ flexShrink: 0, marginTop: 2 }} />
            <div style={{ flex: 1 }}>
              <strong>{result.filename}</strong> ingested successfully:{" "}
              {result.rows_processed.toLocaleString()} daily rows across{" "}
              {result.campaigns_upserted} campaigns.
            </div>
            <button
              className="btn btn-primary"
              type="button"
              onClick={onUploadSuccess}
            >
              View Dashboard
            </button>
          </div>
        )}
      </div>

      <div className="card" style={{ marginTop: 20 }}>
        <div className="card-title">
          <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
            <FileSpreadsheet size={18} />
            Recent Upload Audit Logs (MongoDB)
          </span>
        </div>
        {logs.length === 0 ? (
          <p style={{ color: "var(--text-muted)", margin: 0 }}>
            No uploads recorded yet.
          </p>
        ) : (
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>Filename</th>
                  <th>Rows</th>
                  <th>Status</th>
                  <th>Details</th>
                  <th>Timestamp (UTC)</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((log, idx) => (
                  <tr key={idx}>
                    <td>
                      <strong>{log.filename}</strong>
                    </td>
                    <td>{log.row_count.toLocaleString()}</td>
                    <td>
                      <span
                        className={`badge ${
                          log.status === "success" ? "badge-success" : "badge-danger"
                        }`}
                      >
                        {log.status}
                      </span>
                    </td>
                    <td style={{ whiteSpace: "normal", maxWidth: 360 }}>
                      {log.error_message || "Ingested into PostgreSQL"}
                    </td>
                    <td>{new Date(log.uploaded_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
