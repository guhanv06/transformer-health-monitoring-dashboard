import React from "react";
import { AlertCircle, BrainCircuit, CheckCircle2, Wrench } from "lucide-react";
import { StatusBadge } from "../components/StatusBadge";
import { useTelemetry } from "../context/TelemetryContext";
import { formatIST } from "../utils/formatters";

export const AiPredictionsPage: React.FC = () => {
  const { predictions } = useTelemetry();
  const latest = predictions?.latest;
  const history = predictions?.history || [];

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-white">AI Predictive Maintenance</h1>
        <p className="text-xs text-slate-400">
          Explainable anomaly detection combining deterministic rules with Scikit-Learn IsolationForest
        </p>
      </div>

      {predictions?.model_disclaimer && (
        <div className="rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-4 py-3 text-xs text-cyan-200">
          {predictions.model_disclaimer}
        </div>
      )}

      {!latest ? (
        <div className="scada-card flex h-44 items-center justify-center p-6 text-xs text-slate-400">
          Insufficient data — awaiting telemetry readings to perform predictive anomaly analysis.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
          <div className="scada-card space-y-4 p-5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium uppercase tracking-wider text-slate-400">
                Fault Risk Assessment
              </span>
              <BrainCircuit className="h-4 w-4 text-cyan-400" />
            </div>

            <div className="flex items-baseline justify-between">
              <div>
                <div className="font-mono text-3xl font-semibold text-white">
                  {latest.risk_score.toFixed(1)}
                  <span className="text-sm text-slate-400"> / 100</span>
                </div>
                <div className="mt-1 text-xs text-slate-400">Anomaly Severity Index</div>
              </div>
              <StatusBadge label={latest.risk_level} />
            </div>

            <div className="space-y-2 border-t border-slate-800 pt-3 text-xs">
              <div className="flex justify-between">
                <span className="text-slate-400">Inference Engine</span>
                <span className="font-mono text-cyan-300">{latest.inference_engine}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">ML Model Active</span>
                <span className="font-medium text-slate-200">
                  {latest.is_ml_model_used ? "Yes (IsolationForest)" : "Rule-Based Only"}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Dataset Sufficiency</span>
                <span
                  className={
                    latest.data_sufficiency === "INSUFFICIENT_DATA" ? "text-amber-400" : "text-emerald-400"
                  }
                >
                  {latest.data_sufficiency === "INSUFFICIENT_DATA" ? "Insufficient data (<5 samples)" : "Sufficient"}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Last Analysis</span>
                <span className="font-mono text-slate-300">{formatIST(latest.timestamp_utc)}</span>
              </div>
            </div>
          </div>

          <div className="scada-card space-y-4 p-5 lg:col-span-2">
            <div>
              <h2 className="text-sm font-semibold text-white">Identified Anomalies &amp; Contributing Sensors</h2>
              <div className="mt-2 flex flex-wrap gap-2">
                {latest.detected_anomalies.length === 0 ? (
                  <span className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-xs text-emerald-300">
                    <CheckCircle2 className="h-3.5 w-3.5" /> No anomalies detected
                  </span>
                ) : (
                  latest.detected_anomalies.map((anom) => (
                    <span
                      key={anom}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-1 text-xs text-amber-300"
                    >
                      <AlertCircle className="h-3.5 w-3.5" /> {anom}
                    </span>
                  ))
                )}
              </div>

              {latest.contributing_sensors.length > 0 && (
                <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
                  <span className="text-slate-400">Contributing Sensors:</span>
                  {latest.contributing_sensors.map((s) => (
                    <span key={s} className="rounded bg-slate-800 px-2 py-0.5 font-mono text-cyan-300">
                      {s}
                    </span>
                  ))}
                </div>
              )}
            </div>

            <div className="rounded-lg border border-slate-800 bg-[#0a101d] p-4">
              <div className="text-xs font-semibold text-slate-200">Reason for Prediction</div>
              <p className="mt-1 text-xs leading-relaxed text-slate-300">{latest.reasoning}</p>
            </div>

            <div className="rounded-lg border border-cyan-500/20 bg-cyan-500/5 p-4">
              <div className="flex items-center gap-2 text-xs font-semibold text-cyan-300">
                <Wrench className="h-3.5 w-3.5" />
                Recommended Maintenance Action
              </div>
              <p className="mt-1 text-xs leading-relaxed text-slate-200">{latest.recommended_action}</p>
            </div>
          </div>
        </div>
      )}

      {/* Prediction History */}
      <div className="scada-card overflow-hidden">
        <div className="border-b border-slate-800 px-5 py-3.5">
          <h2 className="text-sm font-semibold text-white">Prediction History</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#0b1220] text-slate-400">
              <tr>
                <th className="px-4 py-2.5">Timestamp (IST)</th>
                <th className="px-4 py-2.5">Source</th>
                <th className="px-4 py-2.5">Engine</th>
                <th className="px-4 py-2.5">Risk</th>
                <th className="px-4 py-2.5">Anomalies</th>
                <th className="px-4 py-2.5">Recommendation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {history.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-6 text-center text-slate-500">
                    No prediction records stored yet.
                  </td>
                </tr>
              ) : (
                history.slice(0, 20).map((p) => (
                  <tr key={p.id} className="hover:bg-slate-800/30">
                    <td className="whitespace-nowrap px-4 py-2.5 font-mono text-slate-300">
                      {formatIST(p.timestamp_utc)}
                    </td>
                    <td className="px-4 py-2.5 font-mono text-slate-300">{p.data_source}</td>
                    <td className="px-4 py-2.5 font-mono text-cyan-300">{p.inference_engine}</td>
                    <td className="px-4 py-2.5">
                      <StatusBadge label={`${p.risk_level} (${p.risk_score})`} variant={p.risk_level} />
                    </td>
                    <td className="max-w-xs truncate px-4 py-2.5 text-slate-300">
                      {p.detected_anomalies.length > 0 ? p.detected_anomalies.join(", ") : "None"}
                    </td>
                    <td className="max-w-sm truncate px-4 py-2.5 text-slate-400">{p.recommended_action}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
