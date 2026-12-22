import React, { useCallback, useEffect, useState } from "react";
import { Download, FileSpreadsheet, FileText } from "lucide-react";
import { useTelemetry } from "../context/TelemetryContext";
import { api } from "../services/api";
import { triggerBlobDownload } from "../utils/formatters";

interface ReportPreview {
  project_name: string;
  transformer_code: string;
  transformer_name: string;
  nominal_primary_v: number;
  nominal_secondary_v: number;
  period: string;
  start_ist: string;
  end_ist: string;
  total_readings: number;
  voltage_stats: { min_v: number | null; max_v: number | null; avg_v: number | null };
  temperature_stats: { min_avg_c: number | null; max_c: number | null; avg_c: number | null };
  health_trend: { latest_score: number | null; latest_condition: string; avg_score: number | null };
  alert_summary: { total: number; critical: number; warning: number; active: number };
  detected_anomalies: string[];
  ai_recommendations: string[];
}

export const ReportsPage: React.FC = () => {
  const { dataSourceFilter } = useTelemetry();
  const [period, setPeriod] = useState<"daily" | "weekly" | "monthly" | "custom">("daily");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [preview, setPreview] = useState<ReportPreview | null>(null);
  const [loading, setLoading] = useState(false);

  const buildQuery = useCallback(() => {
    const params = new URLSearchParams({
      transformer_code: "TR-001",
      period,
      data_source: dataSourceFilter,
    });
    if (period === "custom" && startDate) {
      params.set("start", new Date(`${startDate}T00:00:00+05:30`).toISOString());
    }
    if (period === "custom" && endDate) {
      params.set("end", new Date(`${endDate}T23:59:59+05:30`).toISOString());
    }
    return params;
  }, [period, startDate, endDate, dataSourceFilter]);

  const loadPreview = useCallback(async () => {
    setLoading(true);
    try {
      const params = buildQuery();
      const res = await api.get<ReportPreview>(`/api/v1/reports/preview?${params.toString()}`);
      setPreview(res);
    } finally {
      setLoading(false);
    }
  }, [buildQuery]);

  useEffect(() => {
    loadPreview();
  }, [loadPreview]);

  const handleDownload = async (format: "pdf" | "csv") => {
    const params = buildQuery();
    params.set("format", format);
    const blob = await api.download(`/api/v1/reports/download?${params.toString()}`);
    triggerBlobDownload(blob, `transformer_report_TR-001_${period}.${format}`);
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-white">Engineering Reports</h1>
          <p className="text-xs text-slate-400">
            Generate dynamic PDF &amp; CSV reports directly from persisted telemetry, health, and alert records
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => handleDownload("csv")}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3 py-2 text-xs font-medium text-slate-200 hover:bg-slate-700"
          >
            <FileSpreadsheet className="h-4 w-4 text-emerald-400" />
            Download CSV
          </button>
          <button
            type="button"
            onClick={() => handleDownload("pdf")}
            className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-600 px-3 py-2 text-xs font-medium text-white hover:bg-cyan-500"
          >
            <Download className="h-4 w-4" />
            Download PDF Report
          </button>
        </div>
      </div>

      {/* Period Controls */}
      <div className="scada-card flex flex-wrap items-center gap-3 p-4">
        <FileText className="h-4 w-4 text-cyan-400" />
        {(["daily", "weekly", "monthly", "custom"] as const).map((p) => (
          <button
            key={p}
            type="button"
            onClick={() => setPeriod(p)}
            className={`rounded-md px-3 py-1.5 text-xs font-medium capitalize transition ${
              period === p
                ? "bg-cyan-600 text-white"
                : "border border-slate-700 bg-slate-900 text-slate-300 hover:bg-slate-800"
            }`}
          >
            {p} Report
          </button>
        ))}

        {period === "custom" && (
          <div className="flex items-center gap-2">
            <input
              type="date"
              aria-label="Report start date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="scada-input py-1 text-xs"
            />
            <input
              type="date"
              aria-label="Report end date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="scada-input py-1 text-xs"
            />
          </div>
        )}
      </div>

      {loading || !preview ? (
        <div className="scada-card p-8 text-center text-xs text-slate-400">Building report preview...</div>
      ) : (
        <div className="scada-card space-y-5 p-6">
          <div className="border-b border-slate-800 pb-4">
            <div className="text-xs uppercase tracking-wider text-cyan-400">{preview.project_name}</div>
            <h2 className="mt-1 text-lg font-semibold text-white">
              {preview.transformer_code} — {preview.transformer_name}
            </h2>
            <div className="mt-1 text-xs text-slate-400">
              Period: {preview.start_ist} to {preview.end_ist} • Stored Readings: {preview.total_readings}
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
            <div className="rounded-lg border border-slate-800 bg-[#0a101d] p-4">
              <div className="text-xs text-slate-400">Secondary Voltage (6V Nom)</div>
              <div className="mt-2 space-y-1 font-mono text-xs text-slate-200">
                <div>Avg: {preview.voltage_stats.avg_v ?? "No data"} V</div>
                <div>Min: {preview.voltage_stats.min_v ?? "No data"} V</div>
                <div>Max: {preview.voltage_stats.max_v ?? "No data"} V</div>
              </div>
            </div>
            <div className="rounded-lg border border-slate-800 bg-[#0a101d] p-4">
              <div className="text-xs text-slate-400">Temperature Summary</div>
              <div className="mt-2 space-y-1 font-mono text-xs text-slate-200">
                <div>Avg: {preview.temperature_stats.avg_c ?? "No data"} °C</div>
                <div>Min Avg: {preview.temperature_stats.min_avg_c ?? "No data"} °C</div>
                <div>Peak: {preview.temperature_stats.max_c ?? "No data"} °C</div>
              </div>
            </div>
            <div className="rounded-lg border border-slate-800 bg-[#0a101d] p-4">
              <div className="text-xs text-slate-400">Health Trend</div>
              <div className="mt-2 space-y-1 font-mono text-xs text-slate-200">
                <div>Latest: {preview.health_trend.latest_score ?? "No data"}</div>
                <div>Avg: {preview.health_trend.avg_score ?? "No data"}</div>
                <div>Condition: {preview.health_trend.latest_condition}</div>
              </div>
            </div>
            <div className="rounded-lg border border-slate-800 bg-[#0a101d] p-4">
              <div className="text-xs text-slate-400">Alert Summary</div>
              <div className="mt-2 space-y-1 font-mono text-xs text-slate-200">
                <div>Total: {preview.alert_summary.total}</div>
                <div className="text-red-400">Critical: {preview.alert_summary.critical}</div>
                <div className="text-amber-400">Warning: {preview.alert_summary.warning}</div>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="rounded-lg border border-slate-800 bg-[#0a101d] p-4">
              <div className="text-xs font-semibold text-white">Detected Anomalies</div>
              {preview.detected_anomalies.length === 0 ? (
                <p className="mt-2 text-xs text-slate-500">No anomalies recorded in this period.</p>
              ) : (
                <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-amber-300">
                  {preview.detected_anomalies.map((a) => (
                    <li key={a}>{a}</li>
                  ))}
                </ul>
              )}
            </div>
            <div className="rounded-lg border border-slate-800 bg-[#0a101d] p-4">
              <div className="text-xs font-semibold text-white">AI Recommendations</div>
              {preview.ai_recommendations.length === 0 ? (
                <p className="mt-2 text-xs text-slate-500">No recommendations recorded in this period.</p>
              ) : (
                <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-cyan-200">
                  {preview.ai_recommendations.map((r) => (
                    <li key={r}>{r}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
