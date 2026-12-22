import React from "react";
import { Thermometer, Zap } from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { StatusBadge } from "../components/StatusBadge";
import { useTelemetry } from "../context/TelemetryContext";
import { formatIST, formatShortTimeIST } from "../utils/formatters";

const TEMP_KEYS: { code: "T1" | "T2" | "T3" | "T4"; field: "t1_c" | "t2_c" | "t3_c" | "t4_c"; label: string }[] = [
  { code: "T1", field: "t1_c", label: "Primary Winding Zone" },
  { code: "T2", field: "t2_c", label: "Core Lamination Stack" },
  { code: "T3", field: "t3_c", label: "Secondary Winding / Enclosure" },
  { code: "T4", field: "t4_c", label: "Ambient / Terminal Block" },
];

export const LiveMonitoringPage: React.FC = () => {
  const { latestReading, trendReadings, deviceData, healthBundle } = useTelemetry();
  const transformer = healthBundle?.transformer;
  const sensorsByCode = Object.fromEntries((deviceData?.sensors || []).map((s) => [s.sensor_code, s]));

  const chartData = trendReadings.map((r) => ({
    time: formatShortTimeIST(r.timestamp_utc),
    T1: r.t1_c,
    T2: r.t2_c,
    T3: r.t3_c,
    T4: r.t4_c,
    V1: r.voltage_secondary_v,
  }));

  const vCurr = latestReading?.voltage_secondary_v ?? null;
  const vSensor = sensorsByCode["V1"];
  const nominalSec = transformer?.nominal_secondary_voltage ?? 6.0;
  const vMin = transformer?.voltage_min_v ?? 5.4;
  const vMax = transformer?.voltage_max_v ?? 6.6;
  const vDeviation = vCurr !== null ? vCurr - nominalSec : null;
  const vCondition =
    vCurr === null
      ? "Sensor offline"
      : vCurr > vMax
      ? "Overvoltage"
      : vCurr < vMin
      ? "Undervoltage"
      : "Normal Range";

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-white">Live Sensor Monitoring</h1>
        <p className="text-xs text-slate-400">
          Real-time WebSocket stream for 4 independent temperature channels (T1–T4) and 6V secondary voltage sensor (V1)
        </p>
      </div>

      {/* 4 Temperature Sensor Cards */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {TEMP_KEYS.map(({ code, field, label }) => {
          const val = latestReading ? latestReading[field] : null;
          const sensorMeta = sensorsByCode[code];
          const isOffline = val === null || val === undefined;
          const warnT = transformer?.temp_warning_c ?? 55;
          const critT = transformer?.temp_critical_c ?? 70;
          const status = isOffline
            ? "OFFLINE"
            : val >= critT
            ? "CRITICAL"
            : val >= warnT
            ? "WARNING"
            : "ONLINE";

          return (
            <div key={code} data-testid={`sensor-card-${code}`} className="scada-card p-5">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2">
                    <Thermometer className="h-4 w-4 text-amber-400" />
                    <span className="font-mono text-sm font-semibold text-white">
                      Temperature Sensor {code}
                    </span>
                  </div>
                  <div className="mt-0.5 text-xs text-slate-400">{sensorMeta?.location_label || label}</div>
                </div>
                <StatusBadge label={status} />
              </div>

              <div className="mt-4 flex items-baseline justify-between">
                <div>
                  {isOffline ? (
                    <span className="font-mono text-2xl font-semibold text-slate-500">
                      Sensor offline
                    </span>
                  ) : (
                    <div className="flex items-baseline gap-1.5">
                      <span className="font-mono text-3xl font-semibold text-white">
                        {val.toFixed(1)}
                      </span>
                      <span className="text-sm text-slate-400">°C</span>
                    </div>
                  )}
                  <div className="mt-1 text-[11px] text-slate-400">
                    Validity: {isOffline ? "No data" : latestReading?.is_valid ? "Valid" : "Invalid"} • Unit: °C
                  </div>
                </div>

                <div className="text-right text-xs">
                  <div className="text-slate-400">Max Recorded</div>
                  <div className="font-mono font-semibold text-slate-200">
                    {sensorMeta?.max_recorded_value !== null && sensorMeta?.max_recorded_value !== undefined
                      ? `${sensorMeta.max_recorded_value.toFixed(1)} °C`
                      : "No data"}
                  </div>
                  <div className="mt-1 text-[11px] text-slate-500">
                    Updated: {formatIST(latestReading?.timestamp_utc || sensorMeta?.last_reading_at)}
                  </div>
                </div>
              </div>

              <div className="mt-4 h-32 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="time" stroke="#64748b" fontSize={10} />
                    <YAxis stroke="#64748b" fontSize={10} domain={["auto", "auto"]} />
                    <Tooltip
                      contentStyle={{ backgroundColor: "#0f1726", borderColor: "#334155", fontSize: 11 }}
                    />
                    <Line
                      type="monotone"
                      dataKey={code}
                      stroke="#f59e0b"
                      strokeWidth={2}
                      dot={false}
                      connectNulls={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          );
        })}
      </div>

      {/* Voltage Sensor Card */}
      <div data-testid="sensor-card-V1" className="scada-card p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <Zap className="h-4 w-4 text-cyan-400" />
              <span className="font-mono text-sm font-semibold text-white">
                Voltage Sensor V1 (Secondary Winding — 6V AC Nominal)
              </span>
            </div>
            <div className="mt-0.5 text-xs text-slate-400">
              {vSensor?.calibration_note || "ZMPT101B calibrated to 6V AC secondary side of 230V/6V transformer"}
            </div>
          </div>
          <StatusBadge
            label={vCondition}
            variant={
              vCurr === null ? "OFFLINE" : vCondition === "Normal Range" ? "NORMAL" : "WARNING"
            }
          />
        </div>

        <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
          <div>
            <div className="text-xs text-slate-400">Current Secondary Voltage</div>
            <div className="mt-1 font-mono text-2xl font-semibold text-white">
              {vCurr !== null ? `${vCurr.toFixed(3)} V` : "No data"}
            </div>
          </div>
          <div>
            <div className="text-xs text-slate-400">Configured Normal Range</div>
            <div className="mt-1 font-mono text-sm font-medium text-slate-200">
              {vMin.toFixed(1)} V – {vMax.toFixed(1)} V AC
            </div>
          </div>
          <div>
            <div className="text-xs text-slate-400">Deviation from {nominalSec.toFixed(1)}V Nominal</div>
            <div className="mt-1 font-mono text-sm font-medium text-cyan-300">
              {vDeviation !== null
                ? `${vDeviation >= 0 ? "+" : ""}${vDeviation.toFixed(3)} V`
                : "No data"}
            </div>
          </div>
          <div>
            <div className="text-xs text-slate-400">Last Updated / Validity</div>
            <div className="mt-1 font-mono text-xs text-slate-300">
              {vCurr !== null ? "Valid" : "Sensor offline"} • {formatIST(latestReading?.timestamp_utc)}
            </div>
          </div>
        </div>

        <div className="mt-4 h-48 w-full">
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
                dataKey="V1"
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
    </div>
  );
};
