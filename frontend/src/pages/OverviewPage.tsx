import React from "react";
import { Activity, AlertTriangle, Cpu, Radio, Thermometer, Zap } from "lucide-react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis, Legend } from "recharts";
import { HealthGauge } from "../components/HealthGauge";
import { SimulationBanner } from "../components/SimulationBanner";
import { StatusBadge } from "../components/StatusBadge";
import { useTelemetry } from "../context/TelemetryContext";
import { formatIST, formatShortTimeIST, formatMetric } from "../utils/formatters";

const WINDOWS = ["15m", "1h", "6h", "24h", "7d"] as const;
function Metric({ label, value, unit, note, icon: Icon }: {
  label: string; value: number | null | undefined; unit: string; note: string; icon: typeof Thermometer;
}) {
  const shown = typeof value === "number" && Number.isFinite(value) ? value.toFixed(2) : "—";
  return <section className="scada-card min-w-0 p-5">
    <div className="flex items-center justify-between gap-2">
      <h2 className="text-sm font-medium text-slate-600">{label}</h2>
      <span className="rounded-xl bg-blue-50 p-2 text-blue-700"><Icon className="h-4 w-4" /></span>
    </div>
    <div className="mt-3 flex items-baseline gap-2"><span className="font-mono text-3xl font-semibold tracking-tight text-slate-900">{shown}</span><span className="text-sm text-slate-500">{unit}</span></div>
    <p className="mt-2 text-xs leading-relaxed text-slate-500">{note}</p>
  </section>;
}
export const OverviewPage: React.FC = () => {
  const { latestReading, trendReadings, healthBundle, alertsData, trendWindow, setTrendWindow, activeMode, loading } = useTelemetry();
  const reading = latestReading?.is_valid ? latestReading : null;
  const transformer = healthBundle?.transformer;
  const t1 = reading?.t1_c ?? null, t2 = reading?.t2_c ?? null;
  const peak = t1 !== null && t2 !== null && Number.isFinite(t1) && Number.isFinite(t2) ? Math.max(t1,t2) : null;
  const score = peak === null ? null : Math.max(0, Math.min(100, 100 - (peak - 40) * 2.5));
  const condition = score === null ? "NO DATA" : score >= 80 ? "NORMAL" : score >= 50 ? "WARNING" : "CRITICAL";
  const source = reading?.data_source;
  const chartData = trendReadings.filter(r => r.is_valid && source && r.data_source === source).map(r => ({
    time: formatShortTimeIST(r.timestamp_utc), probe1: r.t1_c, probe2: r.t2_c
  }));
  const chartReady = chartData.some(r => r.probe1 != null || r.probe2 != null);
  const simulated = source === "SIMULATION";
  const sourceLabel = simulated ? "Simulation" : source === "HARDWARE" ? (activeMode === "LIVE HARDWARE" ? "Hardware · latest sample" : "Hardware · last known sample") : "Awaiting telemetry";
  return <div className="space-y-6">
    <header className="flex flex-wrap items-end justify-between gap-3">
      <div><div className="mb-1 text-xs font-semibold uppercase tracking-widest text-blue-700">Monitoring workspace / Overview</div>
      <h1 className="text-3xl font-semibold tracking-tight">Transformer Overview</h1>
      <p className="mt-1 text-sm text-slate-600">Condition monitoring · Open Lab prototype</p></div>
      <div className="text-right text-xs text-slate-600"><div className="font-semibold">{sourceLabel}</div><div className="mt-1">Last sample: {formatIST(reading?.timestamp_utc)}</div></div>
    </header>
    {simulated && <div role="status" className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">Simulation data — these readings are not physical transformer measurements.</div>}
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <Metric label="Temperature · Probe 1" value={t1} unit="°C" note="DS18B20 · channel T1" icon={Thermometer}/>
      <Metric label="Temperature · Probe 2" value={t2} unit="°C" note="DS18B20 · channel T2" icon={Thermometer}/>
      <Metric label="Secondary voltage" value={reading?.voltage_secondary_v} unit="V AC" note={simulated ? "Simulated voltage" : "Calibration not verified"} icon={Zap}/>
      <Metric label="Load current" value={null} unit="A" note="ACS712 · integration and calibration pending" icon={Activity}/>
    </div>
    <div className="grid gap-4 xl:grid-cols-5">
      <section className="scada-card p-6 xl:col-span-2">
        <h2 className="text-base font-semibold">Temperature health score</h2><p className="mt-1 text-xs text-slate-500">Rule-based prototype assessment · not full THI</p>
        <div className="my-6 flex flex-wrap items-center gap-5"><HealthGauge score={score} category="Score / 100" size={132}/>
          <div className="min-w-0 flex-1"><StatusBadge label={condition}/><div className="mt-3 text-sm font-medium text-slate-600">Peak of two probes</div><div className="mt-1 font-mono text-xl font-semibold">{formatMetric(peak,"°C",2,"—")}</div><div className="mt-1 text-xs text-slate-500">Peak reporting sensor: <span className="font-semibold">{peak === null ? "—" : t1! >= t2! ? "T1" : "T2"}</span></div></div>
        </div>
        <div className="border-t border-slate-200 pt-3 text-xs leading-relaxed text-slate-600">100 at or below 40°C; decreases to 0 at 80°C. Demonstration thresholds only. Full THI and validated AI prediction pending.</div>
      </section>
      <section className="scada-card p-6 xl:col-span-3">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div><h2 className="text-base font-semibold">Temperature trends</h2><p className="mt-1 text-xs text-slate-500">Two probes · {sourceLabel}</p></div>
          <div className="flex flex-wrap gap-1 rounded-lg bg-slate-100 p-1">{WINDOWS.map(w => <button type="button" key={w} aria-pressed={trendWindow === w} onClick={() => setTrendWindow(w)} className={"rounded-md px-2.5 py-1.5 text-xs font-medium " + (trendWindow === w ? "bg-white text-blue-700 shadow-sm" : "text-slate-600 hover:bg-white")}>{w}</button>)}</div>
        </div>
        <div className="mt-4 h-64 w-full">{chartReady ? <ResponsiveContainer width="100%" height="100%"><LineChart data={chartData}>
          <CartesianGrid stroke="#e2e8f0" strokeDasharray="3 3" vertical={false}/><XAxis dataKey="time" stroke="#64748b" fontSize={11} minTickGap={28}/><YAxis stroke="#64748b" fontSize={11} unit="°C" domain={["auto","auto"]}/>
          <Tooltip contentStyle={{backgroundColor:"#fff",borderColor:"#e2e8f0",borderRadius:12,fontSize:12}}/><Legend wrapperStyle={{fontSize:12}}/>
          <Line type="monotone" dataKey="probe1" name="Probe 1" stroke="#2563eb" strokeWidth={2.5} dot={chartData.length === 1} connectNulls={false} isAnimationActive={false}/>
          <Line type="monotone" dataKey="probe2" name="Probe 2" stroke="#0891b2" strokeWidth={2.5} dot={chartData.length === 1} connectNulls={false} isAnimationActive={false}/>
          </LineChart></ResponsiveContainer> : <div className="flex h-full items-center justify-center rounded-xl border border-dashed border-slate-200 px-5 text-center text-sm text-slate-500">{loading ? "Loading telemetry…" : "No temperature samples in this window. Connect the gateway or use the labelled simulation."}</div>}</div>
      </section>
    </div>
    <div className="grid gap-4 lg:grid-cols-3">
      <section className="scada-card p-5"><div className="flex items-center gap-2"><Cpu className="h-5 w-5 text-blue-700"/><h2 className="font-semibold">Transformer asset</h2></div>
        <svg viewBox="0 0 260 110" className="mx-auto mt-3 h-28 w-full" role="img" aria-label="Single phase transformer with two temperature probes; schematic, not measured mounting positions">
          <rect x="83" y="12" width="94" height="86" rx="12" fill="#f1f5f9" stroke="#94a3b8" strokeWidth="2"/><rect x="105" y="28" width="50" height="54" rx="6" fill="white" stroke="#94a3b8" strokeWidth="5"/>
          {[0,1,2,3,4].map(i=><g key={i}><path d={"M85 "+(32+i*10)+" H116"} stroke="#2563eb" strokeWidth="5" strokeLinecap="round"/><path d={"M144 "+(32+i*10)+" H175"} stroke="#0891b2" strokeWidth="5" strokeLinecap="round"/></g>)}
          <path d="M83 30H37 M177 79H223" stroke="#64748b" strokeWidth="1.5" strokeDasharray="4 3"/><circle cx="83" cy="30" r="5" fill="#2563eb"/><circle cx="177" cy="79" r="5" fill="#0891b2"/>
          <text x="10" y="25" fontSize="10" fill="#334155">Probe 1</text><text x="207" y="94" fontSize="10" fill="#334155">Probe 2</text>
        </svg><div className="flex justify-between text-sm"><span>{transformer?.transformer_code || "TR-001"}</span><span className="text-slate-600">Single Phase</span></div><p className="mt-2 text-xs text-slate-500">Second node: not commissioned · diagram illustrative</p>
      </section>
      <section className="scada-card p-5"><div className="flex items-center gap-2"><Radio className="h-5 w-5 text-blue-700"/><h2 className="font-semibold">LoRa communication</h2></div>
        <div className="my-5 grid grid-cols-2 gap-3"><div><div className="text-xs text-slate-500">RSSI</div><div className="mt-1 font-mono text-xl font-semibold">{formatMetric(reading?.rssi,"dBm",0,"—")}</div></div><div><div className="text-xs text-slate-500">SNR</div><div className="mt-1 font-mono text-xl font-semibold">{formatMetric(reading?.snr,"dB",2,"—")}</div></div></div>
        <div className="flex items-center justify-between gap-1 rounded-lg bg-slate-50 p-3 text-center text-xs text-slate-600"><span>Sensor node</span><span aria-hidden="true">→</span><span>Gateway</span><span aria-hidden="true">→</span><span>Dashboard</span></div><p className="mt-3 text-xs text-slate-500">433 MHz · point-to-point · {sourceLabel}</p>
      </section>
      <section className="scada-card p-5"><div className="flex items-center gap-2"><AlertTriangle className="h-5 w-5 text-blue-700"/><h2 className="font-semibold">Active alerts</h2></div>
        <div className="mt-4 font-mono text-3xl font-semibold">{alertsData ? alertsData.active_count : "—"}</div><p className="mt-2 text-sm text-slate-600">{alertsData ? "Unresolved backend alerts" : "Alert data unavailable"}</p>
        <div className="mt-4 flex flex-wrap gap-3 text-xs"><span className="text-red-700">Critical: {alertsData?.critical_count ?? "—"}</span><span className="text-amber-700">Warning: {alertsData?.warning_count ?? "—"}</span></div><p className="mt-3 text-xs text-slate-500">Backend thresholds may differ from the prototype temperature score.</p>
      </section>
    </div>
    <details className="scada-card p-4"><summary className="cursor-pointer text-sm font-semibold text-slate-700">Simulation controls</summary><div className="mt-3"><SimulationBanner/></div></details>
  </div>;
};
