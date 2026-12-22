import React, { useEffect, useState } from "react";
import { Save, Shield, Sliders } from "lucide-react";
import { SimulationBanner } from "../components/SimulationBanner";
import { useAuth } from "../context/AuthContext";
import { useTelemetry } from "../context/TelemetryContext";
import { api } from "../services/api";
import { User } from "../types";
import { formatIST } from "../utils/formatters";

interface AuditEntry {
  id: number;
  username: string;
  action: string;
  resource_type: string;
  resource_id: string | null;
  timestamp_utc: string;
}

export const SettingsPage: React.FC = () => {
  const { isAdmin } = useAuth();
  const { healthBundle, refreshAll } = useTelemetry();
  const tr = healthBundle?.transformer;

  const [nominalPrimary, setNominalPrimary] = useState(230);
  const [nominalSecondary, setNominalSecondary] = useState(6);
  const [vMin, setVMin] = useState(5.4);
  const [vMax, setVMax] = useState(6.6);
  const [tempWarn, setTempWarn] = useState(55);
  const [tempCrit, setTempCrit] = useState(70);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  const [users, setUsers] = useState<User[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditEntry[]>([]);

  useEffect(() => {
    if (tr) {
      setNominalPrimary(tr.nominal_primary_voltage);
      setNominalSecondary(tr.nominal_secondary_voltage);
      setVMin(tr.voltage_min_v);
      setVMax(tr.voltage_max_v);
      setTempWarn(tr.temp_warning_c);
      setTempCrit(tr.temp_critical_c);
    }
  }, [tr]);

  useEffect(() => {
    if (isAdmin) {
      api.get<User[]>("/api/v1/users").then(setUsers).catch(() => {});
      api.get<AuditEntry[]>("/api/v1/system/audit-logs?limit=20").then(setAuditLogs).catch(() => {});
    }
  }, [isAdmin]);

  const handleSaveConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavedMsg(null);
    await api.put("/api/v1/transformer/config?transformer_code=TR-001", {
      nominal_primary_voltage: nominalPrimary,
      nominal_secondary_voltage: nominalSecondary,
      voltage_min_v: vMin,
      voltage_max_v: vMax,
      temp_warning_c: tempWarn,
      temp_critical_c: tempCrit,
    });
    await refreshAll();
    setSavedMsg("Transformer thresholds saved successfully.");
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-white">System Settings &amp; Simulation</h1>
        <p className="text-xs text-slate-400">
          Configurable transformer thresholds, simulation control panel, user roles, and audit trail
        </p>
      </div>

      <SimulationBanner />

      {/* Threshold Configuration */}
      <form onSubmit={handleSaveConfig} className="scada-card space-y-4 p-5">
        <div className="flex items-center gap-2 text-sm font-semibold text-white">
          <Sliders className="h-4 w-4 text-cyan-400" />
          Transformer Voltage &amp; Thermal Threshold Configuration
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs text-slate-400">Nominal Primary Voltage (V AC)</label>
            <input
              type="number"
              step="0.1"
              disabled={!isAdmin}
              value={nominalPrimary}
              onChange={(e) => setNominalPrimary(Number(e.target.value))}
              className="scada-input w-full font-mono"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">Nominal Secondary Sensor Voltage (V AC)</label>
            <input
              type="number"
              step="0.1"
              disabled={!isAdmin}
              value={nominalSecondary}
              onChange={(e) => setNominalSecondary(Number(e.target.value))}
              className="scada-input w-full font-mono"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">Secondary Min Warning (V AC)</label>
            <input
              type="number"
              step="0.1"
              disabled={!isAdmin}
              value={vMin}
              onChange={(e) => setVMin(Number(e.target.value))}
              className="scada-input w-full font-mono"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">Secondary Max Warning (V AC)</label>
            <input
              type="number"
              step="0.1"
              disabled={!isAdmin}
              value={vMax}
              onChange={(e) => setVMax(Number(e.target.value))}
              className="scada-input w-full font-mono"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">Temperature Warning Threshold (°C)</label>
            <input
              type="number"
              step="0.5"
              disabled={!isAdmin}
              value={tempWarn}
              onChange={(e) => setTempWarn(Number(e.target.value))}
              className="scada-input w-full font-mono"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-400">Temperature Critical Threshold (°C)</label>
            <input
              type="number"
              step="0.5"
              disabled={!isAdmin}
              value={tempCrit}
              onChange={(e) => setTempCrit(Number(e.target.value))}
              className="scada-input w-full font-mono"
            />
          </div>
        </div>

        {savedMsg && <div className="text-xs text-emerald-400">{savedMsg}</div>}

        {isAdmin ? (
          <button
            type="submit"
            className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-600 px-4 py-2 text-xs font-medium text-white hover:bg-cyan-500"
          >
            <Save className="h-3.5 w-3.5" />
            Save Configuration
          </button>
        ) : (
          <div className="text-xs text-slate-500">Administrator role required to modify thresholds.</div>
        )}
      </form>

      {isAdmin && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          <div className="scada-card overflow-hidden">
            <div className="flex items-center gap-2 border-b border-slate-800 px-5 py-3.5 text-sm font-semibold text-white">
              <Shield className="h-4 w-4 text-cyan-400" />
              User Accounts &amp; RBAC
            </div>
            <table className="w-full text-left text-xs">
              <thead className="bg-[#0b1220] text-slate-400">
                <tr>
                  <th className="px-4 py-2">Username</th>
                  <th className="px-4 py-2">Role</th>
                  <th className="px-4 py-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {users.map((u) => (
                  <tr key={u.id}>
                    <td className="px-4 py-2 font-mono text-slate-200">{u.username}</td>
                    <td className="px-4 py-2 text-cyan-300">{u.role}</td>
                    <td className="px-4 py-2 text-emerald-400">{u.is_active ? "Active" : "Disabled"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="scada-card overflow-hidden">
            <div className="border-b border-slate-800 px-5 py-3.5 text-sm font-semibold text-white">
              Recent Security &amp; Operations Audit Trail
            </div>
            <div className="max-h-72 overflow-y-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-[#0b1220] text-slate-400">
                  <tr>
                    <th className="px-4 py-2">Time (IST)</th>
                    <th className="px-4 py-2">User</th>
                    <th className="px-4 py-2">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {auditLogs.map((log) => (
                    <tr key={log.id}>
                      <td className="whitespace-nowrap px-4 py-2 font-mono text-slate-400">
                        {formatIST(log.timestamp_utc)}
                      </td>
                      <td className="px-4 py-2 font-mono text-slate-200">{log.username}</td>
                      <td className="px-4 py-2 text-cyan-300">{log.action}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
