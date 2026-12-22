import React, { useCallback, useEffect, useState } from "react";
import { Download, Filter } from "lucide-react";
import {
  Brush,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useTelemetry } from "../context/TelemetryContext";
import { api } from "../services/api";
import { TelemetryHistoryResponse } from "../types";
import { formatShortTimeIST, triggerBlobDownload } from "../utils/formatters";

export const SensorAnalyticsPage: React.FC = () => {
  const { dataSourceFilter } = useTelemetry();
  const [windowRange, setWindowRange] = useState("24h");
  const [selectedSensor, setSelectedSensor] = useState("ALL");
  const [onlyAbnormal, setOnlyAbnormal] = useState(false);
  const [historyData, setHistoryData] = useState<TelemetryHistoryResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get<TelemetryHistoryResponse>(
        `/api/v1/telemetry/history?transformer_code=TR-001&window=${windowRange}&data_source=${dataSourceFilter}&only_abnormal=${onlyAbnormal}&page_size=200`
      );
      setHistoryData(res);
    } finally {
      setLoading(false);
    }
  }, [windowRange, dataSourceFilter, onlyAbnormal]);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  const handleExportCsv = async () => {
    const blob = await api.download(
      `/api/v1/telemetry/export?transformer_code=TR-001&data_source=${dataSourceFilter}`
    );
    triggerBlobDownload(blob, "transformer_sensor_analytics.csv");
  };

  const items = [...(historyData?.items || [])].reverse();
  const abnormalCount = items.filter(
    (r) =>
      !r.is_valid ||
      (r.max_temp_c !== null && r.max_temp_c >= 55) ||
      (r.voltage_secondary_v !== null && (r.voltage_secondary_v < 5.4 || r.voltage_secondary_v > 6.6))
  ).length;
  const abnormalPct = items.length > 0 ? ((abnormalCount / items.length) * 100).toFixed(1) : "0.0";

  const chartData = items.map((r) => ({
    time: formatShortTimeIST(r.timestamp_utc),
    T1: r.t1_c,
    T2: r.t2_c,
    T3: r.t3_c,
    T4: r.t4_c,
    V1: r.voltage_secondary_v,
  }));

  const summary = historyData?.summary;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-white">Sensor Analytics</h1>
          <p className="text-xs text-slate-400">
            Multi-sensor comparison, min/max/avg statistics, abnormal reading frequency, and interactive zoom
          </p>
        </div>
        <button
          type="button"
          onClick={handleExportCsv}
          className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-600 px-3 py-2 text-xs font-medium text-white hover:bg-cyan-500"
        >
          <Download className="h-3.5 w-3.5" />
          Export CSV
        </button>
      </div>

      {/* Filters */}
      <div className="scada-card flex flex-wrap items-center gap-3 p-4">
        <Filter className="h-4 w-4 text-cyan-400" />
        <select
          aria-label="Analytics time window"
          value={windowRange}
          onChange={(e) => setWindowRange(e.target.value)}
          className="scada-input py-1.5 text-xs"
        >
          <option value="15m">Last 15 Minutes</option>
          <option value="1h">Last 1 Hour</option>
          <option value="6h">Last 6 Hours</option>
          <option value="24h">Last 24 Hours</option>
          <option value="7d">Last 7 Days</option>
        </select>

        <select
          aria-label="Sensor filter"
          value={selectedSensor}
          onChange={(e) => setSelectedSensor(e.target.value)}
          className="scada-input py-1.5 text-xs"
        >
          <option value="ALL">All Temperature Sensors (T1–T4)</option>
          <option value="T1">T1 Only</option>
          <option value="T2">T2 Only</option>
          <option value="T3">T3 Only</option>
          <option value="T4">T4 Only</option>
        </select>

        <label className="flex items-center gap-2 text-xs text-slate-300">
          <input
            type="checkbox"
            checked={onlyAbnormal}
            onChange={(e) => setOnlyAbnormal(e.target.checked)}
            className="rounded border-slate-600 bg-slate-900 text-cyan-500"
          />
          Abnormal Readings Only
        </label>
      </div>

      {/* Summary Metrics */}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4 xl:grid-cols-7">
        <div className="scada-card p-3.5">
          <div className="text-[11px] text-slate-400">Max Temp</div>
          <div className="mt-1 font-mono text-lg font-semibold text-red-400">
            {summary?.max_temperature !== null && summary?.max_temperature !== undefined ? `${summary.max_temperature}°C` : "No data"}
          </div>
        </div>
        <div className="scada-card p-3.5">
          <div className="text-[11px] text-slate-400">Min Temp</div>
          <div className="mt-1 font-mono text-lg font-semibold text-cyan-300">
            {summary?.min_temperature !== null && summary?.min_temperature !== undefined ? `${summary.min_temperature}°C` : "No data"}
          </div>
        </div>
        <div className="scada-card p-3.5">
          <div className="text-[11px] text-slate-400">Avg Temp</div>
          <div className="mt-1 font-mono text-lg font-semibold text-amber-300">
            {summary?.avg_temperature !== null && summary?.avg_temperature !== undefined ? `${summary.avg_temperature}°C` : "No data"}
          </div>
        </div>
        <div className="scada-card p-3.5">
          <div className="text-[11px] text-slate-400">Max Voltage (6V)</div>
          <div className="mt-1 font-mono text-lg font-semibold text-white">
            {summary?.max_voltage !== null && summary?.max_voltage !== undefined ? `${summary.max_voltage}V` : "No data"}
          </div>
        </div>
        <div className="scada-card p-3.5">
          <div className="text-[11px] text-slate-400">Min Voltage (6V)</div>
          <div className="mt-1 font-mono text-lg font-semibold text-white">
            {summary?.min_voltage !== null && summary?.min_voltage !== undefined ? `${summary.min_voltage}V` : "No data"}
          </div>
        </div>
        <div className="scada-card p-3.5">
          <div className="text-[11px] text-slate-400">Avg Voltage (6V)</div>
          <div className="mt-1 font-mono text-lg font-semibold text-cyan-300">
            {summary?.avg_voltage !== null && summary?.avg_voltage !== undefined ? `${summary.avg_voltage}V` : "No data"}
          </div>
        </div>
        <div className="scada-card p-3.5">
          <div className="text-[11px] text-slate-400">Abnormal Rate</div>
          <div className="mt-1 font-mono text-lg font-semibold text-amber-400">{abnormalPct}%</div>
        </div>
      </div>

      {/* Charts */}
      {loading ? (
        <div className="scada-card p-10 text-center text-xs text-slate-400">Loading sensor analytics...</div>
      ) : chartData.length === 0 ? (
        <div className="scada-card p-10 text-center text-xs text-slate-500">
          No historical samples match the selected filters.
        </div>
      ) : (
        <div className="space-y-5">
          <div className="scada-card p-5">
            <h2 className="mb-3 text-sm font-semibold text-white">
              Individual Temperature Sensor Comparison (°C)
            </h2>
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="time" stroke="#64748b" fontSize={11} />
                  <YAxis stroke="#64748b" fontSize={11} unit="°C" />
                  <Tooltip contentStyle={{ backgroundColor: "#0f1726", borderColor: "#334155", fontSize: 12 }} />
                  <Legend />
                  {(selectedSensor === "ALL" || selectedSensor === "T1") && (
                    <Line type="monotone" dataKey="T1" stroke="#38bdf8" dot={false} strokeWidth={2} />
                  )}
                  {(selectedSensor === "ALL" || selectedSensor === "T2") && (
                    <Line type="monotone" dataKey="T2" stroke="#f59e0b" dot={false} strokeWidth={2} />
                  )}
                  {(selectedSensor === "ALL" || selectedSensor === "T3") && (
                    <Line type="monotone" dataKey="T3" stroke="#ef4444" dot={false} strokeWidth={2} />
                  )}
                  {(selectedSensor === "ALL" || selectedSensor === "T4") && (
                    <Line type="monotone" dataKey="T4" stroke="#10b981" dot={false} strokeWidth={2} />
                  )}
                  <Brush dataKey="time" height={24} stroke="#38bdf8" fill="#0b1220" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="scada-card p-5">
            <h2 className="mb-3 text-sm font-semibold text-white">
              Historical Secondary Voltage (V AC — 6V Nominal)
            </h2>
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="time" stroke="#64748b" fontSize={11} />
                  <YAxis stroke="#64748b" fontSize={11} unit="V" domain={["auto", "auto"]} />
                  <Tooltip contentStyle={{ backgroundColor: "#0f1726", borderColor: "#334155", fontSize: 12 }} />
                  <Legend />
                  <Line type="monotone" dataKey="V1" name="Secondary Voltage (V)" stroke="#38bdf8" dot={false} strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
