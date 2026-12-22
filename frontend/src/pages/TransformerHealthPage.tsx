import React from "react";
import { HeartPulse, Info } from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { HealthGauge } from "../components/HealthGauge";
import { StatusBadge } from "../components/StatusBadge";
import { useTelemetry } from "../context/TelemetryContext";
import { formatIST, formatShortTimeIST } from "../utils/formatters";

export const TransformerHealthPage: React.FC = () => {
  const { healthBundle } = useTelemetry();
  const current = healthBundle?.current_health;
  const history = healthBundle?.history || [];

  const subScores = [
    { label: "Thermal Condition (35% weight)", value: current?.thermal_score ?? null },
    { label: "Voltage Condition (25% weight)", value: current?.voltage_score ?? null },
    { label: "Sensor Condition (15% weight)", value: current?.sensor_score ?? null },
    { label: "Communication Condition (15% weight)", value: current?.communication_score ?? null },
    { label: "Historical Trend (10% weight)", value: current?.trend_score ?? null },
  ];

  const chartData = history.map((h) => ({
    time: formatShortTimeIST(h.timestamp_utc),
    score: h.overall_score,
  }));

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-white">Transformer Health Monitoring</h1>
        <p className="text-xs text-slate-400">
          Transparent weighted health scoring derived from validated sensor readings and configured thresholds
        </p>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <div className="scada-card flex flex-col items-center justify-center p-6 text-center">
          <HealthGauge score={current?.overall_score} category={current?.category} size={160} />
          <div className="mt-4 flex items-center gap-2">
            <StatusBadge label={current?.condition || "OFFLINE"} />
            <span className="text-xs text-slate-400">
              Fault Risk: <strong className="text-slate-200">{current?.fault_risk_level || "Unknown"}</strong>
            </span>
          </div>
          <div className="mt-2 text-xs text-slate-500">
            Last evaluated: {formatIST(current?.timestamp_utc)}
          </div>
        </div>

        <div className="scada-card space-y-4 p-6 lg:col-span-2">
          <div className="flex items-center gap-2 text-sm font-semibold text-white">
            <HeartPulse className="h-4 w-4 text-cyan-400" />
            Subsystem Health Breakdown
          </div>

          <div className="space-y-3">
            {subScores.map((item) => {
              const val = item.value;
              const pct = val !== null ? Math.max(0, Math.min(100, val)) : 0;
              const barColor =
                val === null
                  ? "bg-slate-700"
                  : val >= 85
                  ? "bg-emerald-500"
                  : val >= 65
                  ? "bg-cyan-500"
                  : val >= 45
                  ? "bg-amber-500"
                  : "bg-red-500";
              return (
                <div key={item.label}>
                  <div className="mb-1 flex justify-between text-xs">
                    <span className="text-slate-300">{item.label}</span>
                    <span className="font-mono font-semibold text-white">
                      {val !== null ? `${val.toFixed(1)} / 100` : "No data"}
                    </span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-slate-800">
                    <div className={`h-full transition-all duration-300 ${barColor}`} style={{ width: `${pct}%` }} />
                  </div>
                </div>
              );
            })}
          </div>

          <div className="rounded-lg border border-slate-800 bg-[#0a101d] p-4">
            <div className="flex items-center gap-2 text-xs font-semibold text-cyan-300">
              <Info className="h-4 w-4" />
              Health Score Explanation
            </div>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-300">
              {current?.explanation || "No health evaluations recorded yet. Start simulation or connect ESP32 hardware."}
            </p>
          </div>
        </div>
      </div>

      <div className="scada-card p-5">
        <h2 className="mb-3 text-sm font-semibold text-white">Health Score Trend</h2>
        {chartData.length === 0 ? (
          <div className="flex h-52 items-center justify-center rounded-lg border border-dashed border-slate-800 text-xs text-slate-500">
            No health history available yet.
          </div>
        ) : (
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="time" stroke="#64748b" fontSize={11} />
                <YAxis stroke="#64748b" fontSize={11} domain={[0, 100]} />
                <Tooltip contentStyle={{ backgroundColor: "#0f1726", borderColor: "#334155", fontSize: 12 }} />
                <Area
                  type="monotone"
                  dataKey="score"
                  name="Health Score"
                  stroke="#10b981"
                  fill="#10b981"
                  fillOpacity={0.18}
                  strokeWidth={2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>
    </div>
  );
};
