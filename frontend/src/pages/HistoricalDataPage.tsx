import React, { useCallback, useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, Download } from "lucide-react";
import { useTelemetry } from "../context/TelemetryContext";
import { api } from "../services/api";
import { TelemetryHistoryResponse } from "../types";
import { formatIST, triggerBlobDownload } from "../utils/formatters";

export const HistoricalDataPage: React.FC = () => {
  const { dataSourceFilter } = useTelemetry();
  const [page, setPage] = useState(1);
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [onlyAbnormal, setOnlyAbnormal] = useState(false);
  const [data, setData] = useState<TelemetryHistoryResponse | null>(null);
  const [loading, setLoading] = useState(false);

  const pageSize = 25;

  const loadHistory = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        transformer_code: "TR-001",
        data_source: dataSourceFilter,
        only_abnormal: String(onlyAbnormal),
        page: String(page),
        page_size: String(pageSize),
      });
      if (startDate) params.set("start", new Date(`${startDate}T00:00:00+05:30`).toISOString());
      if (endDate) params.set("end", new Date(`${endDate}T23:59:59+05:30`).toISOString());
      const res = await api.get<TelemetryHistoryResponse>(`/api/v1/telemetry/history?${params.toString()}`);
      setData(res);
    } finally {
      setLoading(false);
    }
  }, [page, startDate, endDate, onlyAbnormal, dataSourceFilter]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const totalPages = data ? Math.max(1, Math.ceil(data.total / pageSize)) : 1;

  const handleExport = async () => {
    const params = new URLSearchParams({
      transformer_code: "TR-001",
      data_source: dataSourceFilter,
    });
    if (startDate) params.set("start", new Date(`${startDate}T00:00:00+05:30`).toISOString());
    if (endDate) params.set("end", new Date(`${endDate}T23:59:59+05:30`).toISOString());
    const blob = await api.download(`/api/v1/telemetry/export?${params.toString()}`);
    triggerBlobDownload(blob, "transformer_historical_data.csv");
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-white">Historical Telemetry Data</h1>
          <p className="text-xs text-slate-400">
            Paginated time-series ledger displayed in Asia/Kolkata (IST) with raw secondary voltage and sensor values
          </p>
        </div>
        <button
          type="button"
          onClick={handleExport}
          className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-600 px-3 py-2 text-xs font-medium text-white hover:bg-cyan-500"
        >
          <Download className="h-3.5 w-3.5" />
          Export CSV
        </button>
      </div>

      <div className="scada-card flex flex-wrap items-center gap-3 p-4">
        <input
          type="date"
          aria-label="History start date"
          value={startDate}
          onChange={(e) => {
            setPage(1);
            setStartDate(e.target.value);
          }}
          className="scada-input py-1.5 text-xs"
        />
        <input
          type="date"
          aria-label="History end date"
          value={endDate}
          onChange={(e) => {
            setPage(1);
            setEndDate(e.target.value);
          }}
          className="scada-input py-1.5 text-xs"
        />
        <label className="flex items-center gap-2 text-xs text-slate-300">
          <input
            type="checkbox"
            checked={onlyAbnormal}
            onChange={(e) => {
              setPage(1);
              setOnlyAbnormal(e.target.checked);
            }}
            className="rounded border-slate-600 bg-slate-900"
          />
          Abnormal Readings Only
        </label>
      </div>

      <div className="scada-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#0b1220] text-slate-400">
              <tr>
                <th className="px-4 py-2.5">Timestamp (IST)</th>
                <th className="px-4 py-2.5">Source</th>
                <th className="px-4 py-2.5">6V Sec (V)</th>
                <th className="px-4 py-2.5">230V Pri Eq</th>
                <th className="px-4 py-2.5">T1 (°C)</th>
                <th className="px-4 py-2.5">T2 (°C)</th>
                <th className="px-4 py-2.5">T3 (°C)</th>
                <th className="px-4 py-2.5">T4 (°C)</th>
                <th className="px-4 py-2.5">LoRa RSSI</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70 font-mono">
              {loading ? (
                <tr>
                  <td colSpan={9} className="px-4 py-6 text-center font-sans text-slate-400">
                    Loading historical data...
                  </td>
                </tr>
              ) : !data || data.items.length === 0 ? (
                <tr>
                  <td colSpan={9} className="px-4 py-8 text-center font-sans text-slate-500">
                    No historical telemetry records found.
                  </td>
                </tr>
              ) : (
                data.items.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-800/30">
                    <td className="whitespace-nowrap px-4 py-2 text-slate-300">
                      {formatIST(r.timestamp_utc)}
                    </td>
                    <td className="px-4 py-2">
                      <span className={r.data_source === "HARDWARE" ? "text-emerald-400" : "text-amber-400"}>
                        {r.data_source}
                      </span>
                    </td>
                    <td className="px-4 py-2 text-cyan-300">
                      {r.voltage_secondary_v !== null ? r.voltage_secondary_v.toFixed(2) : "No data"}
                    </td>
                    <td className="px-4 py-2 text-slate-400">
                      {r.voltage_primary_est_v !== null ? `${r.voltage_primary_est_v.toFixed(1)}V` : "No data"}
                    </td>
                    <td className="px-4 py-2 text-slate-200">{r.t1_c !== null ? r.t1_c.toFixed(1) : "No data"}</td>
                    <td className="px-4 py-2 text-slate-200">{r.t2_c !== null ? r.t2_c.toFixed(1) : "No data"}</td>
                    <td className="px-4 py-2 text-slate-200">{r.t3_c !== null ? r.t3_c.toFixed(1) : "No data"}</td>
                    <td className="px-4 py-2 text-slate-200">{r.t4_c !== null ? r.t4_c.toFixed(1) : "No data"}</td>
                    <td className="px-4 py-2 text-slate-400">{r.rssi !== null ? `${r.rssi} dBm` : "N/A"}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        <div className="flex items-center justify-between border-t border-slate-800 px-4 py-3 text-xs text-slate-400">
          <span>
            Showing page {page} of {totalPages} ({data?.total ?? 0} total readings)
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="rounded border border-slate-700 p-1.5 hover:bg-slate-800 disabled:opacity-40"
              aria-label="Previous page"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
            <button
              type="button"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="rounded border border-slate-700 p-1.5 hover:bg-slate-800 disabled:opacity-40"
              aria-label="Next page"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
