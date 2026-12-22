import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { api, getWebSocketUrl } from "../services/api";
import {
  AlertListResponse,
  DataSource,
  DeviceManagementResponse,
  OperatingMode,
  PredictionBundle,
  SimulationScenario,
  SimulationStatus,
  SystemStatus,
  TelemetryHistoryResponse,
  TelemetryReading,
  TransformerHealthBundle,
} from "../types";
import { useAuth } from "./AuthContext";

interface TelemetryContextValue {
  latestReading: TelemetryReading | null;
  trendReadings: TelemetryReading[];
  healthBundle: TransformerHealthBundle | null;
  alertsData: AlertListResponse | null;
  predictions: PredictionBundle | null;
  deviceData: DeviceManagementResponse | null;
  simulationStatus: SimulationStatus | null;
  systemStatus: SystemStatus | null;
  activeMode: OperatingMode;
  wsConnected: boolean;
  dataSourceFilter: "ALL" | DataSource;
  setDataSourceFilter: (src: "ALL" | DataSource) => void;
  trendWindow: "15m" | "1h" | "6h" | "24h" | "7d";
  setTrendWindow: (w: "15m" | "1h" | "6h" | "24h" | "7d") => void;
  loading: boolean;
  error: string | null;
  refreshAll: () => Promise<void>;
  startSimulation: (scenario: SimulationScenario, speed: number) => Promise<void>;
  stopSimulation: () => Promise<void>;
  resetSimulation: () => Promise<void>;
}

const TelemetryContext = createContext<TelemetryContextValue | undefined>(undefined);

export const TelemetryProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { token, user } = useAuth();
  const [latestReading, setLatestReading] = useState<TelemetryReading | null>(null);
  const [trendReadings, setTrendReadings] = useState<TelemetryReading[]>([]);
  const [healthBundle, setHealthBundle] = useState<TransformerHealthBundle | null>(null);
  const [alertsData, setAlertsData] = useState<AlertListResponse | null>(null);
  const [predictions, setPredictions] = useState<PredictionBundle | null>(null);
  const [deviceData, setDeviceData] = useState<DeviceManagementResponse | null>(null);
  const [simulationStatus, setSimulationStatus] = useState<SimulationStatus | null>(null);
  const [systemStatus, setSystemStatus] = useState<SystemStatus | null>(null);
  const [wsConnected, setWsConnected] = useState(false);
  const [dataSourceFilter, setDataSourceFilter] = useState<"ALL" | DataSource>("ALL");
  const [trendWindow, setTrendWindow] = useState<"15m" | "1h" | "6h" | "24h" | "7d">("1h");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimerRef = useRef<number | null>(null);

  const refreshAll = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    try {
      const srcParam = dataSourceFilter === "ALL" ? "" : `&data_source=${dataSourceFilter}`;
      const [latest, history, health, alerts, preds, devs, sim, sys] = await Promise.all([
        api.get<TelemetryReading | null>(`/api/v1/telemetry/latest?transformer_code=TR-001${srcParam}`),
        api.get<TelemetryHistoryResponse>(
          `/api/v1/telemetry/history?transformer_code=TR-001&window=${trendWindow}&page_size=120${srcParam}`
        ),
        api.get<TransformerHealthBundle>(
          `/api/v1/transformer/health?transformer_code=TR-001${srcParam}`
        ),
        api.get<AlertListResponse>(`/api/v1/alerts?transformer_code=TR-001&limit=100${srcParam}`),
        api.get<PredictionBundle>(`/api/v1/predictions?transformer_code=TR-001${srcParam}`),
        api.get<DeviceManagementResponse>(`/api/v1/devices?transformer_code=TR-001`),
        api.get<SimulationStatus>(`/api/v1/simulation/status`),
        api.get<SystemStatus>(`/api/v1/system/status`),
      ]);
      setLatestReading(latest);
      setTrendReadings([...history.items].reverse());
      setHealthBundle(health);
      setAlertsData(alerts);
      setPredictions(preds);
      setDeviceData(devs);
      setSimulationStatus(sim);
      setSystemStatus(sys);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load monitoring data");
    } finally {
      setLoading(false);
    }
  }, [token, dataSourceFilter, trendWindow]);

  useEffect(() => {
    if (token && user) {
      refreshAll();
    }
  }, [token, user, refreshAll]);

  useEffect(() => {
    if (!token || !user) return;

    let cancelled = false;
    let attempt = 0;

    const connectWs = () => {
      if (cancelled) return;
      try {
        const ws = new WebSocket(getWebSocketUrl(token));
        wsRef.current = ws;

        ws.onopen = () => {
          attempt = 0;
          setWsConnected(true);
        };

        ws.onmessage = (event) => {
          try {
            const msg = JSON.parse(event.data);
            if (msg.event === "telemetry_update" || msg.event === "communication_interruption" || msg.event === "device_offline") {
              refreshAll();
            }
          } catch {
            // ignore ping/pong text
          }
        };

        ws.onclose = () => {
          setWsConnected(false);
          if (!cancelled) {
            attempt += 1;
            const delay = Math.min(15000, 1000 * Math.pow(1.5, attempt));
            reconnectTimerRef.current = window.setTimeout(connectWs, delay);
          }
        };

        ws.onerror = () => {
          ws.close();
        };
      } catch {
        setWsConnected(false);
      }
    };

    connectWs();

    const pingInterval = window.setInterval(() => {
      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.send("ping");
      }
    }, 20000);

    return () => {
      cancelled = true;
      window.clearInterval(pingInterval);
      if (reconnectTimerRef.current) {
        window.clearTimeout(reconnectTimerRef.current);
      }
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [token, user, refreshAll]);

  const startSimulation = useCallback(
    async (scenario: SimulationScenario, speed: number) => {
      const sim = await api.post<SimulationStatus>("/api/v1/simulation/start", {
        scenario,
        speed,
        transformer_code: "TR-001",
      });
      setSimulationStatus(sim);
      await refreshAll();
    },
    [refreshAll]
  );

  const stopSimulation = useCallback(async () => {
    const sim = await api.post<SimulationStatus>("/api/v1/simulation/stop");
    setSimulationStatus(sim);
    await refreshAll();
  }, [refreshAll]);

  const resetSimulation = useCallback(async () => {
    const sim = await api.post<SimulationStatus>("/api/v1/simulation/reset");
    setSimulationStatus(sim);
    await refreshAll();
  }, [refreshAll]);

  const activeMode: OperatingMode =
    simulationStatus?.mode || healthBundle?.active_mode || "DISCONNECTED";

  return (
    <TelemetryContext.Provider
      value={{
        latestReading,
        trendReadings,
        healthBundle,
        alertsData,
        predictions,
        deviceData,
        simulationStatus,
        systemStatus,
        activeMode,
        wsConnected,
        dataSourceFilter,
        setDataSourceFilter,
        trendWindow,
        setTrendWindow,
        loading,
        error,
        refreshAll,
        startSimulation,
        stopSimulation,
        resetSimulation,
      }}
    >
      {children}
    </TelemetryContext.Provider>
  );
};

export function useTelemetry(): TelemetryContextValue {
  const ctx = useContext(TelemetryContext);
  if (!ctx) {
    throw new Error("useTelemetry must be used within TelemetryProvider");
  }
  return ctx;
}
