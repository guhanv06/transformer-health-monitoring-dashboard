import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle, Check, CheckCheck, X } from "lucide-react";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useTelemetry } from "../context/TelemetryContext";
import { api } from "../services/api";
import { AlertItem, AlertListResponse } from "../types";
import { formatIST } from "../utils/formatters";

export const AlertsPage: React.FC = () => {
  const { canOperate } = useAuth();
  const { dataSourceFilter, refreshAll } = useTelemetry();
  const [severity, setSeverity] = useState("ALL");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [alertsRes, setAlertsRes] = useState<AlertListResponse | null>(null);
  const [selected, setSelected] = useState<AlertItem | null>(null);
  const [loading, setLoading] = useState(false);

  const loadAlerts = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        transformer_code: "TR-001",
        severity,
        status: statusFilter,
        data_source: dataSourceFilter,
        limit: "100",
      });
      if (startDate) params.set("start", new Date(`${startDate}T00:00:00+05:30`).toISOString());
      if (endDate) params.set("end", new Date(`${endDate}T23:59:59+05:30`).toISOString());
      const res = await api.get<AlertListResponse>(`/api/v1/alerts?${params.toString()}`);
      setAlertsRes(res);
    } finally {
      setLoading(false);
    }
  }, [severity, statusFilter, startDate, endDate, dataSourceFilter]);

  useEffect(() => {
    loadAlerts();
  }, [loadAlerts]);

  const handleAcknowledge = async (alertId: number) => {
    const res = await api.post<{ alert: AlertItem }>(`/api/v1/alerts/${alertId}/acknowledge`);
    setSelected(res.alert);
    await loadAlerts();
    await refreshAll();
  };

  const handleResolve = async (alertId: number) => {
    const res = await api.post<{ alert: AlertItem }>(`/api/v1/alerts/${alertId}/resolve`);
    setSelected(res.alert);
    await loadAlerts();
    await refreshAll();
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-white">Alerts &amp; Notifications</h1>
        <p className="text-xs text-slate-400">
          Deduplicated real-time fault alerts with hysteresis, cooldown tracking, and operator acknowledgement
        </p>
      </div>

      {/* Filters */}
      <div className="scada-card flex flex-wrap items-center gap-3 p-4">
        <select
          aria-label="Filter by severity"
          value={severity}
          onChange={(e) => setSeverity(e.target.value)}
          className="scada-input py-1.5 text-xs"
        >
          <option value="ALL">All Severities</option>
          <option value="CRITICAL">CRITICAL</option>
          <option value="WARNING">WARNING</option>
          <option value="INFO">INFO</option>
        </select>

        <select
          aria-label="Filter by status"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="scada-input py-1.5 text-xs"
        >
          <option value="ALL">All Statuses</option>
          <option value="ACTIVE">ACTIVE</option>
          <option value="ACKNOWLEDGED">ACKNOWLEDGED</option>
          <option value="RESOLVED">RESOLVED</option>
        </select>

        <input
          type="date"
          aria-label="Start date"
          value={startDate}
          onChange={(e) => setStartDate(e.target.value)}
          className="scada-input py-1.5 text-xs"
        />
        <input
          type="date"
          aria-label="End date"
          value={endDate}
          onChange={(e) => setEndDate(e.target.value)}
          className="scada-input py-1.5 text-xs"
        />
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <div className={`scada-card overflow-hidden ${selected ? "lg:col-span-2" : "lg:col-span-3"}`}>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#0b1220] text-slate-400">
                <tr>
                  <th className="px-4 py-2.5">Alert ID</th>
                  <th className="px-4 py-2.5">Severity</th>
                  <th className="px-4 py-2.5">Title &amp; Category</th>
                  <th className="px-4 py-2.5">Sensor</th>
                  <th className="px-4 py-2.5">Reading / Limit</th>
                  <th className="px-4 py-2.5">Status</th>
                  <th className="px-4 py-2.5">Last Triggered (IST)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {loading ? (
                  <tr>
                    <td colSpan={7} className="px-4 py-6 text-center text-slate-400">
                      Loading alerts...
                    </td>
                  </tr>
                ) : !alertsRes || alertsRes.items.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="px-4 py-8 text-center text-slate-500">
                      No alerts match the selected filters.
                    </td>
                  </tr>
                ) : (
                  alertsRes.items.map((a) => (
                    <tr
                      key={a.id}
                      onClick={() => setSelected(a)}
                      className={`cursor-pointer transition hover:bg-slate-800/40 ${
                        selected?.id === a.id ? "bg-cyan-500/10" : ""
                      }`}
                    >
                      <td className="whitespace-nowrap px-4 py-2.5 font-mono text-cyan-300">
                        {a.alert_code}
                      </td>
                      <td className="px-4 py-2.5">
                        <StatusBadge label={a.severity} />
                      </td>
                      <td className="px-4 py-2.5">
                        <div className="font-medium text-slate-200">{a.title}</div>
                        <div className="text-[11px] text-slate-400">
                          {a.category} • {a.data_source} (×{a.occurrence_count})
                        </div>
                      </td>
                      <td className="px-4 py-2.5 font-mono text-slate-300">{a.sensor_code || "SYSTEM"}</td>
                      <td className="whitespace-nowrap px-4 py-2.5 font-mono text-slate-300">
                        {a.current_value !== null ? `${a.current_value} ${a.unit || ""}` : "No data"}
                        {a.threshold_value !== null ? ` / ${a.threshold_value} ${a.unit || ""}` : ""}
                      </td>
                      <td className="px-4 py-2.5">
                        <StatusBadge
                          label={a.status}
                          variant={a.status === "RESOLVED" ? "NORMAL" : a.status === "ACKNOWLEDGED" ? "WARNING" : a.severity}
                        />
                      </td>
                      <td className="whitespace-nowrap px-4 py-2.5 font-mono text-slate-400">
                        {formatIST(a.last_triggered_at)}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Details Panel */}
        {selected && (
          <div data-testid="alert-details-panel" className="scada-card space-y-4 p-5">
            <div className="flex items-start justify-between">
              <div>
                <div className="font-mono text-xs text-cyan-400">{selected.alert_code}</div>
                <h2 className="mt-1 text-base font-semibold text-white">{selected.title}</h2>
              </div>
              <button
                type="button"
                onClick={() => setSelected(null)}
                aria-label="Close alert details"
                className="rounded p-1 text-slate-400 hover:bg-slate-800"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="flex items-center gap-2">
              <StatusBadge label={selected.severity} />
              <StatusBadge
                label={selected.status}
                variant={selected.status === "RESOLVED" ? "NORMAL" : "WARNING"}
              />
            </div>

            <div className="space-y-2 text-xs">
              <div>
                <span className="text-slate-400">Description:</span>
                <p className="mt-1 text-slate-200">{selected.description}</p>
              </div>
              <div>
                <span className="text-slate-400">Recommended Action:</span>
                <p className="mt-1 rounded-lg border border-cyan-500/20 bg-cyan-500/5 p-2.5 text-cyan-200">
                  {selected.recommended_action}
                </p>
              </div>
              <div className="grid grid-cols-2 gap-2 pt-2">
                <div>
                  <span className="text-slate-400">First Triggered</span>
                  <div className="font-mono text-slate-200">{formatIST(selected.first_triggered_at)}</div>
                </div>
                <div>
                  <span className="text-slate-400">Occurrences</span>
                  <div className="font-mono text-slate-200">{selected.occurrence_count}</div>
                </div>
              </div>
            </div>

            {canOperate ? (
              <div className="flex gap-2 border-t border-slate-800 pt-4">
                <button
                  type="button"
                  disabled={selected.status !== "ACTIVE"}
                  onClick={() => handleAcknowledge(selected.id)}
                  className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-amber-600 px-3 py-2 text-xs font-semibold text-white hover:bg-amber-500 disabled:opacity-40"
                >
                  <Check className="h-3.5 w-3.5" />
                  Acknowledge
                </button>
                <button
                  type="button"
                  disabled={selected.status === "RESOLVED"}
                  onClick={() => handleResolve(selected.id)}
                  className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-2 text-xs font-semibold text-white hover:bg-emerald-500 disabled:opacity-40"
                >
                  <CheckCheck className="h-3.5 w-3.5" />
                  Resolve
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-1.5 border-t border-slate-800 pt-3 text-xs text-slate-500">
                <AlertTriangle className="h-3.5 w-3.5" />
                Viewer role cannot acknowledge alerts.
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
