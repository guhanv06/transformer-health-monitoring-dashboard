import React from "react";
import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  Cpu,
  Flame,
  Minus,
  Radio,
  Thermometer,
  Zap,
} from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { HealthGauge } from "../components/HealthGauge";
import { SimulationBanner } from "../components/SimulationBanner";
import { StatusBadge } from "../components/StatusBadge";
import { useTelemetry } from "../context/TelemetryContext";
import { formatIST, formatShortTimeIST } from "../utils/formatters";

const WINDOWS: { value: "15m" | "1h" | "6h" | "24h" | "7d"; label: string }[] = [
  { value: "15m", label: "Last 15m" },
  { value: "1h", label: "Last 1h" },
  { value: "6h", label: "Last 6h" },
  { value: "24h", label: "Last 24h" },
  { value: "7d", label: "Last 7d" },
];

export const OverviewPage: React.FC = () => {
  const {
    latestReading,
    trendReadings,
    healthBundle,
    alertsData,
    deviceData,
    trendWindow,
    setTrendWindow,
  } = useTelemetry();

  const health = healthBundle?.current_health;
  const transformer = healthBundle?.transformer;
  const esp32 = deviceData?.devices.find((d) => d.device_code === "ESP32-001") || deviceData?.devices[0];

  const prevReading =
    trendReadings.length >= 2 ? trendReadings[trendReadings.length - 2] : null;

  const vCurr = latestReading?.voltage_secondary_v ?? null;
  const vPrev = prevReading?.voltage_secondary_v ?? null;
  const vDelta = vCurr !== null && vPrev !== null ? vCurr - vPrev : null;

  const tAvgCurr = latestReading?.avg_temp_c ?? null;
  const tAvgPrev = prevReading?.avg_temp_c ?? null;
  const tDelta = tAvgCurr !== null && tAvgPrev !== null ? tAvgCurr - tAvgPrev : null;

  const voltageAbnormal =
    vCurr !== null &&
    transformer !== undefined &&
    (vCurr < transformer.voltage_min_v || vCurr > transformer.voltage_max_v);

  const chartData = trendReadings.map((r) => ({
    time: formatShortTimeIST(r.timestamp_utc),
    voltage: r.voltage_secondary_v,
    avgTemp: r.avg_temp_c,
    maxTemp: r.max_temp_c,
  }));

  const renderTrend = (delta: number | null, unit: string) => {
    if (delta === null) return <span className="text-xs text-slate-500">Awaiting baseline</span>;
    if (Math.abs(delta) < 0.01) {
      return (
        <span className="inline-flex items-center gap-1 text-xs text-slate-400">
          <Minus className="h-3.5 w-3.5" /> Steady
        </span>
      );
    }
    if (delta > 0) {
      return (
        <span className="inline-flex items-center gap-1 text-xs text-amber-400">
          <ArrowUpRight className="h-3.5 w-3.5" /> +{delta.toFixed(2)} {unit}
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1 text-xs text-cyan-400">
        <ArrowDownRight className="h-3.5 w-3.5" /> {delta.toFixed(2)} {unit}
      </span>
    );
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-white">
            Transformer Overview
          </h1>
          <p className="text-xs text-slate-400">
            Real-time single-phase distribution transformer health, LoRa telemetry, and edge anomaly summary
          </p>
        </div>
        {latestReading && (
          <span className="rounded-md border border-slate-800 bg-[#0f1726] px-2.5 py-1 text-xs text-slate-300">
            Last Source:{" "}
            <strong className={latestReading.data_source === "HARDWARE" ? "text-emerald-400" : "text-amber-400"}>
              {latestReading.data_source}
            </strong>
          </span>
        )}
      </div>

      <SimulationBanner />

      {/* 6 KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {/* A. Health Score */}
        <div className="scada-card flex items-center justify-between p-5">
          <div className="space-y-2">
            <div className="text-xs font-medium uppercase tracking-wider text-slate-400">
              Transformer Health Score
            </div>
            <div className="flex items-center gap-2">
              <StatusBadge label={health?.condition || "OFFLINE"} />
            </div>
            <p className="max-w-[200px] text-xs text-slate-400">
              {health ? `Category: ${health.category} (${health.fault_risk_level} Risk)` : "No telemetry received yet"}
            </p>
          </div>
          <HealthGauge score={health?.overall_score} category={health?.category} size={112} />
        </div>

        {/* B. Voltage */}
        <div className="scada-card flex flex-col justify-between p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium uppercase tracking-wider text-slate-400">
              Secondary Voltage (6V Sensor)
            </span>
            <Zap className="h-4 w-4 text-cyan-400" />
          </div>
          <div className="my-2 flex items-baseline gap-2">
            <span className="font-mono text-3xl font-semibold text-white">
              {vCurr !== null ? vCurr.toFixed(2) : "No data"}
            </span>
            {vCurr !== null && <span className="text-sm text-slate-400">V AC</span>}
          </div>
          <div className="flex items-center justify-between">
            <StatusBadge
              label={vCurr === null ? "OFFLINE" : voltageAbnormal ? "ABNORMAL" : "NORMAL"}
              variant={vCurr === null ? "OFFLINE" : voltageAbnormal ? "WARNING" : "NORMAL"}
            />
            {renderTrend(vDelta, "V")}
          </div>
          <div className="mt-2 text-[11px] text-slate-500">
            Derived Primary Eq (230V nom):{" "}
            {latestReading?.voltage_primary_est_v !== null && latestReading?.voltage_primary_est_v !== undefined
              ? `${latestReading.voltage_primary_est_v.toFixed(1)} V AC`
              : "No data"}
          </div>
        </div>

        {/* C. Average Temperature */}
        <div className="scada-card flex flex-col justify-between p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium uppercase tracking-wider text-slate-400">
              Average Temperature (T1–T4)
            </span>
            <Thermometer className="h-4 w-4 text-amber-400" />
          </div>
          <div className="my-2 flex items-baseline gap-2">
            <span className="font-mono text-3xl font-semibold text-white">
              {tAvgCurr !== null ? tAvgCurr.toFixed(1) : "No data"}
            </span>
            {tAvgCurr !== null && <span className="text-sm text-slate-400">°C</span>}
          </div>
          <div className="flex items-center justify-between">
            <span className="text-xs text-slate-400">Across active channels</span>
            {renderTrend(tDelta, "°C")}
          </div>
        </div>

        {/* D. Maximum Temperature */}
        <div className="scada-card flex flex-col justify-between p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium uppercase tracking-wider text-slate-400">
              Maximum Temperature
            </span>
            <Flame className="h-4 w-4 text-red-400" />
          </div>
          <div className="my-2 flex items-baseline gap-2">
            <span className="font-mono text-3xl font-semibold text-white">
              {latestReading?.max_temp_c !== null && latestReading?.max_temp_c !== undefined
                ? latestReading.max_temp_c.toFixed(1)
                : "No data"}
            </span>
            {latestReading?.max_temp_c !== null && latestReading?.max_temp_c !== undefined && (
              <span className="text-sm text-slate-400">°C</span>
            )}
          </div>
          <div className="flex items-center justify-between text-xs">
            <span className="text-slate-400">Peak Reporting Sensor</span>
            <span className="rounded bg-slate-800 px-2 py-0.5 font-mono font-semibold text-cyan-300">
              {latestReading?.max_temp_sensor || "N/A"}
            </span>
          </div>
        </div>

        {/* E. Active Alerts */}
        <div className="scada-card flex flex-col justify-between p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium uppercase tracking-wider text-slate-400">
              Active Alerts
            </span>
            <AlertTriangle className="h-4 w-4 text-amber-400" />
          </div>
          <div className="my-2 flex items-baseline gap-3">
            <span className="font-mono text-3xl font-semibold text-white">
              {alertsData?.active_count ?? 0}
            </span>
            <span className="text-xs text-slate-400">unresolved</span>
          </div>
          <div className="flex items-center gap-3 text-xs">
            <span className="text-red-400">
              Critical: <strong>{alertsData?.critical_count ?? 0}</strong>
            </span>
            <span className="text-amber-400">
              Warning: <strong>{alertsData?.warning_count ?? 0}</strong>
            </span>
          </div>
        </div>

        {/* F. Device Connectivity */}
        <div className="scada-card flex flex-col justify-between p-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium uppercase tracking-wider text-slate-400">
              ESP32 &amp; LoRa Connectivity
            </span>
            <Radio className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="my-2 flex items-center gap-3">
            <StatusBadge label={`ESP32: ${esp32?.status || "OFFLINE"}`} variant={esp32?.status || "OFFLINE"} />
            <span className="font-mono text-xs text-slate-300">
              RSSI: {esp32?.last_rssi !== null && esp32?.last_rssi !== undefined ? `${esp32.last_rssi} dBm` : "N/A"}
            </span>
          </div>
          <div className="text-xs text-slate-400">
            Last packet: <span className="font-mono text-slate-300">{formatIST(esp32?.last_packet_at)}</span>
          </div>
        </div>
      </div>

      {/* Transformer Overview Panel */}
      <div className="scada-card p-5">
        <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-white">
          <Cpu className="h-4 w-4 text-cyan-400" />
          Transformer Asset Overview
        </div>
        <div className="grid grid-cols-2 gap-4 text-xs sm:grid-cols-3 lg:grid-cols-6">
          <div>
            <div className="text-slate-400">Transformer Name</div>
            <div className="mt-1 font-medium text-slate-100">{transformer?.name || "TR-001"}</div>
          </div>
          <div>
            <div className="text-slate-400">Transformer ID</div>
            <div className="mt-1 font-mono font-semibold text-cyan-400">
              {transformer?.transformer_code || "TR-001"}
            </div>
          </div>
          <div>
            <div className="text-slate-400">Transformer Type</div>
            <div className="mt-1 font-medium text-slate-100">Single Phase</div>
          </div>
          <div>
            <div className="text-slate-400">Nominal Voltage Config</div>
            <div className="mt-1 font-mono text-slate-100">
              {transformer ? `${transformer.nominal_primary_voltage}V / ${transformer.nominal_secondary_voltage}V AC` : "230V / 6V AC"}
            </div>
          </div>
          <div>
            <div className="text-slate-400">Device Status</div>
            <div className="mt-1">
              <StatusBadge label={esp32?.status || "OFFLINE"} />
            </div>
          </div>
          <div>
            <div className="text-slate-400">Last Communication</div>
            <div className="mt-1 font-mono text-slate-200">
              {formatIST(esp32?.last_packet_at)}
            </div>
          </div>
        </div>
      </div>

      {/* Live Trend Charts (Separate charts for Voltage vs Temperature due to distinct units) */}
      <div className="scada-card p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold text-white">Live Telemetry Trends</h2>
            <p className="text-xs text-slate-400">
              Separate measurement charts for Secondary Voltage (V AC) and Temperatures (°C)
            </p>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {WINDOWS.map((w) => (
              <button
                key={w.value}
                type="button"
                onClick={() => setTrendWindow(w.value)}
                className={`rounded-md px-2.5 py-1 text-xs font-medium transition ${
                  trendWindow === w.value
                    ? "bg-cyan-600 text-white"
                    : "border border-slate-700 bg-slate-900 text-slate-300 hover:bg-slate-800"
                }`}
              >
                {w.label}
              </button>
            ))}
          </div>
        </div>

        {chartData.length === 0 ? (
          <div className="flex h-56 items-center justify-center rounded-lg border border-dashed border-slate-800 text-xs text-slate-500">
            No telemetry samples in selected window. Start Simulation Mode or connect ESP32 hardware.
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div>
              <div className="mb-2 text-xs font-medium text-cyan-300">
                Secondary Voltage Trend (V AC — 6V Nominal)
              </div>
              <div className="h-60 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="time" stroke="#64748b" fontSize={11} />
                    <YAxis stroke="#64748b" fontSize={11} domain={["auto", "auto"]} unit="V" />
                    <Tooltip
                      contentStyle={{ backgroundColor: "#0f1726", borderColor: "#334155", fontSize: 12 }}
                    />
                    <Line
                      type="monotone"
                      dataKey="voltage"
                      name="Secondary Voltage (V)"
                      stroke="#38bdf8"
                      strokeWidth={2}
                      dot={false}
                      connectNulls={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div>
              <div className="mb-2 text-xs font-medium text-amber-300">
                Temperature Trend (°C — Average &amp; Peak)
              </div>
              <div className="h-60 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="time" stroke="#64748b" fontSize={11} />
                    <YAxis stroke="#64748b" fontSize={11} domain={["auto", "auto"]} unit="°C" />
                    <Tooltip
                      contentStyle={{ backgroundColor: "#0f1726", borderColor: "#334155", fontSize: 12 }}
                    />
                    <Line
                      type="monotone"
                      dataKey="avgTemp"
                      name="Avg Temp (°C)"
                      stroke="#f59e0b"
                      strokeWidth={2}
                      dot={false}
                      connectNulls={false}
                    />
                    <Line
                      type="monotone"
                      dataKey="maxTemp"
                      name="Max Temp (°C)"
                      stroke="#ef4444"
                      strokeWidth={2}
                      dot={false}
                      connectNulls={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
