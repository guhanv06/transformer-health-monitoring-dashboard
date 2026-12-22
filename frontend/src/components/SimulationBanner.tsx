import React, { useState } from "react";
import { Play, RotateCcw, Square, FlaskConical } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useTelemetry } from "../context/TelemetryContext";
import { SimulationScenario } from "../types";

const SCENARIOS: { value: SimulationScenario; label: string }[] = [
  { value: "normal", label: "1. Normal Transformer Operation" },
  { value: "overheating", label: "2. Overheating Condition" },
  { value: "overvoltage", label: "3. Overvoltage Condition" },
  { value: "undervoltage", label: "4. Undervoltage Condition" },
  { value: "sensor_failure", label: "5. Temperature Sensor Failure" },
  { value: "communication_failure", label: "6. Communication Failure (LoRa)" },
  { value: "multiple_abnormal", label: "7. Multiple Abnormal Conditions" },
];

export const SimulationBanner: React.FC = () => {
  const { canOperate } = useAuth();
  const { simulationStatus, startSimulation, stopSimulation, resetSimulation } = useTelemetry();
  const [scenario, setScenario] = useState<SimulationScenario>(simulationStatus?.scenario || "normal");
  const [speed, setSpeed] = useState<number>(simulationStatus?.speed || 1);
  const [busy, setBusy] = useState(false);

  const running = simulationStatus?.running ?? false;

  const handleStart = async () => {
    setBusy(true);
    try {
      await startSimulation(scenario, speed);
    } finally {
      setBusy(false);
    }
  };

  const handleStop = async () => {
    setBusy(true);
    try {
      await stopSimulation();
    } finally {
      setBusy(false);
    }
  };

  const handleReset = async () => {
    setBusy(true);
    try {
      await resetSimulation();
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="scada-card flex flex-wrap items-center justify-between gap-3 px-4 py-3">
      <div className="flex items-center gap-2.5">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-cyan-500/10 text-cyan-400">
          <FlaskConical className="h-4 w-4" />
        </div>
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-200">
            Simulation Engine Control
            <span
              className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                running ? "bg-amber-500/20 text-amber-300" : "bg-slate-700/60 text-slate-400"
              }`}
            >
              {running ? `RUNNING • TICK ${simulationStatus?.tick_count ?? 0}` : "IDLE"}
            </span>
          </div>
          <p className="text-xs text-slate-400">
            Simulated readings pass through the full backend validation, AI, health, and alert pipeline.
          </p>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <select
          aria-label="Simulation scenario"
          value={scenario}
          onChange={(e) => setScenario(e.target.value as SimulationScenario)}
          disabled={!canOperate || busy}
          className="scada-input py-1.5 text-xs"
        >
          {SCENARIOS.map((s) => (
            <option key={s.value} value={s.value}>
              {s.label}
            </option>
          ))}
        </select>

        <select
          aria-label="Simulation speed"
          value={speed}
          onChange={(e) => setSpeed(Number(e.target.value))}
          disabled={!canOperate || busy}
          className="scada-input py-1.5 text-xs"
        >
          <option value={0.5}>0.5x Speed</option>
          <option value={1}>1x Speed</option>
          <option value={2}>2x Speed</option>
          <option value={5}>5x Speed</option>
        </select>

        {canOperate ? (
          <>
            <button
              type="button"
              onClick={handleStart}
              disabled={busy}
              className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-600 px-3 py-1.5 text-xs font-medium text-white transition hover:bg-cyan-500 disabled:opacity-50"
            >
              <Play className="h-3.5 w-3.5" />
              {running ? "Apply" : "Start Simulation"}
            </button>
            <button
              type="button"
              onClick={handleStop}
              disabled={busy || !running}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:bg-slate-700 disabled:opacity-40"
            >
              <Square className="h-3.5 w-3.5" />
              Stop
            </button>
            <button
              type="button"
              onClick={handleReset}
              disabled={busy}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-medium text-slate-300 transition hover:bg-slate-800 disabled:opacity-40"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Reset
            </button>
          </>
        ) : (
          <span className="text-xs text-slate-500">Read-only viewer role</span>
        )}
      </div>
    </div>
  );
};
