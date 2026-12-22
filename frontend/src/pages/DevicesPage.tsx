import React, { useState } from "react";
import { Cpu, Plus, Power, Radio } from "lucide-react";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { useTelemetry } from "../context/TelemetryContext";
import { api } from "../services/api";
import { formatIST } from "../utils/formatters";

export const DevicesPage: React.FC = () => {
  const { isAdmin } = useAuth();
  const { deviceData, refreshAll } = useTelemetry();
  const [showRegister, setShowRegister] = useState(false);
  const [deviceCode, setDeviceCode] = useState("");
  const [name, setName] = useState("");
  const [firmware, setFirmware] = useState("v1.4.2-edge-ai");
  const [loraId, setLoraId] = useState("SX1278-LORA-02");
  const [formError, setFormError] = useState<string | null>(null);

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    try {
      await api.post("/api/v1/devices", {
        device_code: deviceCode.trim(),
        transformer_code: "TR-001",
        device_type: "ESP32",
        name: name.trim(),
        firmware_version: firmware.trim(),
        lora_module_id: loraId.trim(),
      });
      setDeviceCode("");
      setName("");
      setShowRegister(false);
      await refreshAll();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Failed to register device");
    }
  };

  const toggleEnabled = async (code: string, currentEnabled: boolean) => {
    await api.patch(`/api/v1/devices/${code}`, { is_enabled: !currentEnabled });
    await refreshAll();
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-white">Device &amp; Sensor Management</h1>
          <p className="text-xs text-slate-400">
            ESP32 edge acquisition nodes, LoRa RF telemetry gateways, and calibrated sensor inventory
          </p>
        </div>

        {isAdmin && (
          <button
            type="button"
            onClick={() => setShowRegister((v) => !v)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-600 px-3 py-2 text-xs font-medium text-white hover:bg-cyan-500"
          >
            <Plus className="h-3.5 w-3.5" />
            Register Device
          </button>
        )}
      </div>

      {deviceData?.remote_ota_note && (
        <div className="rounded-lg border border-slate-800 bg-[#0f1726] px-4 py-2.5 text-xs text-slate-400">
          Hardware Capability Notice: {deviceData.remote_ota_note}
        </div>
      )}

      {showRegister && isAdmin && (
        <form onSubmit={handleRegister} className="scada-card space-y-4 p-5">
          <h2 className="text-sm font-semibold text-white">Register New ESP32 / LoRa Node</h2>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-4">
            <input
              required
              placeholder="Device ID (e.g. ESP32-002)"
              value={deviceCode}
              onChange={(e) => setDeviceCode(e.target.value)}
              className="scada-input text-xs"
            />
            <input
              required
              placeholder="Device Name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="scada-input text-xs"
            />
            <input
              placeholder="Firmware Version"
              value={firmware}
              onChange={(e) => setFirmware(e.target.value)}
              className="scada-input text-xs"
            />
            <input
              placeholder="LoRa Module ID"
              value={loraId}
              onChange={(e) => setLoraId(e.target.value)}
              className="scada-input text-xs"
            />
          </div>
          {formError && <div className="text-xs text-red-400">{formError}</div>}
          <div className="flex gap-2">
            <button type="submit" className="rounded-lg bg-cyan-600 px-4 py-2 text-xs font-medium text-white hover:bg-cyan-500">
              Save Device
            </button>
            <button
              type="button"
              onClick={() => setShowRegister(false)}
              className="rounded-lg border border-slate-700 px-4 py-2 text-xs text-slate-300"
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      {/* ESP32 & LoRa Cards */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {(deviceData?.devices || []).map((dev) => (
          <div key={dev.id} className="scada-card space-y-4 p-5">
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-2.5">
                <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-cyan-500/10 text-cyan-400">
                  <Cpu className="h-4 w-4" />
                </div>
                <div>
                  <div className="font-mono text-sm font-semibold text-white">{dev.device_code}</div>
                  <div className="text-xs text-slate-400">{dev.name}</div>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <StatusBadge label={dev.status} />
                {isAdmin && (
                  <button
                    type="button"
                    onClick={() => toggleEnabled(dev.device_code, dev.is_enabled)}
                    title={dev.is_enabled ? "Disable device" : "Enable device"}
                    className="rounded-lg border border-slate-700 p-1.5 text-slate-300 hover:bg-slate-800"
                  >
                    <Power className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 rounded-lg border border-slate-800 bg-[#0a101d] p-3 text-xs sm:grid-cols-3">
              <div>
                <div className="text-slate-400">Firmware</div>
                <div className="mt-0.5 font-mono text-slate-200">{dev.firmware_version || "Unknown"}</div>
              </div>
              <div>
                <div className="text-slate-400">Last Heartbeat</div>
                <div className="mt-0.5 font-mono text-slate-200">{formatIST(dev.last_heartbeat_at)}</div>
              </div>
              <div>
                <div className="text-slate-400">Transmission</div>
                <div className="mt-0.5 font-mono text-slate-200">
                  {dev.is_enabled ? (dev.status === "ONLINE" ? "Active" : "Waiting") : "Disabled"}
                </div>
              </div>
              <div>
                <div className="flex items-center gap-1 text-slate-400">
                  <Radio className="h-3 w-3 text-cyan-400" /> LoRa Module
                </div>
                <div className="mt-0.5 font-mono text-cyan-300">{dev.lora_module_id || "N/A"}</div>
              </div>
              <div>
                <div className="text-slate-400">Packets Rx / Lost</div>
                <div className="mt-0.5 font-mono text-slate-200">
                  {dev.packet_count} / {dev.packet_loss_count}
                </div>
              </div>
              <div>
                <div className="text-slate-400">RSSI / SNR</div>
                <div className="mt-0.5 font-mono text-slate-200">
                  {dev.last_rssi !== null ? `${dev.last_rssi} dBm` : "N/A"} /{" "}
                  {dev.last_snr !== null ? `${dev.last_snr} dB` : "N/A"}
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Sensors Table */}
      <div className="scada-card overflow-hidden">
        <div className="border-b border-slate-800 px-5 py-3.5">
          <h2 className="text-sm font-semibold text-white">Connected Sensors Inventory</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#0b1220] text-slate-400">
              <tr>
                <th className="px-4 py-2.5">Sensor ID</th>
                <th className="px-4 py-2.5">Type</th>
                <th className="px-4 py-2.5">Location</th>
                <th className="px-4 py-2.5">Latest Reading</th>
                <th className="px-4 py-2.5">Status</th>
                <th className="px-4 py-2.5">Calibration</th>
                <th className="px-4 py-2.5">Last Update (IST)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {(deviceData?.sensors || []).map((s) => (
                <tr key={s.id} className="hover:bg-slate-800/30">
                  <td className="px-4 py-2.5 font-mono font-semibold text-cyan-300">{s.sensor_code}</td>
                  <td className="px-4 py-2.5 text-slate-300">{s.sensor_type}</td>
                  <td className="px-4 py-2.5 text-slate-300">{s.location_label}</td>
                  <td className="px-4 py-2.5 font-mono text-white">
                    {s.last_reading_value !== null ? `${s.last_reading_value} ${s.unit}` : "No data"}
                  </td>
                  <td className="px-4 py-2.5">
                    <StatusBadge label={s.status} />
                  </td>
                  <td className="px-4 py-2.5 text-slate-400">{s.calibration_note || "Default 1.0x"}</td>
                  <td className="whitespace-nowrap px-4 py-2.5 font-mono text-slate-400">
                    {formatIST(s.last_reading_at)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
