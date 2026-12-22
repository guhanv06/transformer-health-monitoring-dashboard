import React from "react";
import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider } from "../context/AuthContext";
import { AppRoutes } from "../App";
import { api } from "../services/api";

const mockAdmin = {
  id: 1,
  username: "admin",
  email: "admin@transformer-iot.local",
  full_name: "Admin",
  role: "ADMIN" as const,
  is_active: true,
  created_at: "2026-12-22T00:00:00Z",
};

const alertSample = {
  id: 7,
  alert_code: "ALT-9988AABB",
  transformer_id: 1,
  device_id: 1,
  sensor_code: "T2",
  category: "CRITICAL_TEMPERATURE",
  severity: "CRITICAL" as const,
  title: "Critical Temperature on T2",
  description: "Temperature reached 72.5°C",
  current_value: 72.5,
  threshold_value: 70,
  unit: "°C",
  recommended_action: "Reduce load immediately",
  data_source: "SIMULATION" as const,
  status: "ACTIVE" as const,
  occurrence_count: 2,
  first_triggered_at: "2026-12-22T04:00:00Z",
  last_triggered_at: "2026-12-22T04:01:00Z",
  acknowledged_by: null,
  acknowledged_at: null,
  resolved_at: null,
};

function mockAllRoutes() {
  vi.spyOn(api, "get").mockImplementation(async (path: string) => {
    if (path.startsWith("/api/v1/auth/me")) return mockAdmin;
    if (path.startsWith("/api/v1/telemetry/latest")) return null;
    if (path.startsWith("/api/v1/telemetry/history")) {
      return {
        items: [
          {
            id: 1,
            transformer_id: 1,
            device_id: 1,
            timestamp_utc: "2026-12-22T04:00:00Z",
            received_at_utc: "2026-12-22T04:00:01Z",
            data_source: "SIMULATION",
            voltage_secondary_v: 6.05,
            voltage_primary_est_v: 231.9,
            t1_c: 40,
            t2_c: 72.5,
            t3_c: 41,
            t4_c: 31,
            avg_temp_c: 46.1,
            max_temp_c: 72.5,
            max_temp_sensor: "T2",
            comm_protocol: "LoRa",
            rssi: -75,
            snr: 8,
            is_valid: true,
          },
        ],
        total: 1,
        page: 1,
        page_size: 25,
        summary: {
          avg_voltage: 6.05,
          min_voltage: 6.05,
          max_voltage: 6.05,
          avg_temperature: 46.1,
          min_temperature: 31,
          max_temperature: 72.5,
        },
      };
    }
    if (path.startsWith("/api/v1/transformer/health")) {
      return {
        transformer: {
          id: 1,
          transformer_code: "TR-001",
          name: "Lab Unit",
          location: "Bay A",
          transformer_type: "SINGLE_PHASE",
          nominal_primary_voltage: 230,
          nominal_secondary_voltage: 6,
          voltage_min_v: 5.4,
          voltage_max_v: 6.6,
          voltage_critical_min_v: 5.0,
          voltage_critical_max_v: 7.0,
          temp_warning_c: 55,
          temp_critical_c: 70,
          temp_differential_warning_c: 10,
          is_active: true,
          updated_at: "2026-12-22T04:00:00Z",
        },
        current_health: {
          id: 1,
          transformer_id: 1,
          timestamp_utc: "2026-12-22T04:00:00Z",
          data_source: "SIMULATION",
          overall_score: 45,
          condition: "CRITICAL",
          category: "Critical",
          voltage_score: 92,
          thermal_score: 25,
          sensor_score: 100,
          communication_score: 100,
          trend_score: 70,
          fault_risk_level: "High",
          explanation: "Critical overheating on T2",
          factors: ["T2 critical"],
        },
        history: [],
        active_mode: "SIMULATION MODE",
      };
    }
    if (path.startsWith("/api/v1/alerts")) {
      return {
        items: [alertSample],
        total: 1,
        active_count: 1,
        warning_count: 0,
        critical_count: 1,
      };
    }
    if (path.startsWith("/api/v1/predictions")) {
      return {
        latest: {
          id: 1,
          transformer_id: 1,
          reading_id: 1,
          timestamp_utc: "2026-12-22T04:00:00Z",
          data_source: "SIMULATION",
          inference_engine: "HYBRID_RULE_AND_SKLEARN_IF",
          is_ml_model_used: true,
          data_sufficiency: "SUFFICIENT",
          risk_level: "Critical",
          risk_score: 82,
          detected_anomalies: ["Critical Overheating (T2: 72.5°C)"],
          contributing_sensors: ["T2"],
          reasoning: "T2 exceeded critical threshold.",
          recommended_action: "Reduce load immediately.",
          model_version: "hybrid-rule-if-v1.0.0",
        },
        history: [],
        model_disclaimer: "Anomaly score disclaimer",
      };
    }
    if (path.startsWith("/api/v1/devices")) {
      return { devices: [], sensors: [], remote_ota_supported: false, remote_ota_note: "No OTA" };
    }
    if (path.startsWith("/api/v1/reports/preview")) {
      return {
        project_name: "AI Transformer Health",
        transformer_code: "TR-001",
        transformer_name: "Lab Unit",
        nominal_primary_v: 230,
        nominal_secondary_v: 6,
        period: "daily",
        start_ist: "2026-12-21 IST",
        end_ist: "2026-12-22 IST",
        total_readings: 12,
        voltage_stats: { min_v: 5.9, max_v: 6.1, avg_v: 6.02 },
        temperature_stats: { min_avg_c: 34, max_c: 72.5, avg_c: 45 },
        health_trend: { latest_score: 45, latest_condition: "CRITICAL", avg_score: 70 },
        alert_summary: { total: 1, critical: 1, warning: 0, active: 1 },
        detected_anomalies: ["Critical Overheating"],
        ai_recommendations: ["Reduce load"],
      };
    }
    if (path.startsWith("/api/v1/simulation/status")) {
      return { running: false, scenario: "normal", speed: 1, tick_count: 0, last_tick_at: null, transformer_code: "TR-001", mode: "DISCONNECTED" };
    }
    if (path.startsWith("/api/v1/users")) return [mockAdmin];
    if (path.startsWith("/api/v1/system/audit-logs")) return [];
    return {};
  });
}

function renderRoute(route: string) {
  return render(
    <MemoryRouter initialEntries={[route]}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </MemoryRouter>
  );
}

describe("Secondary SCADA Pages (Health, AI, Alerts, Analytics, History, Reports, Devices, Settings)", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    localStorage.setItem("thm_access_token", "fake-jwt");
    globalThis.WebSocket = vi.fn().mockImplementation(() => ({
      send: vi.fn(),
      close: vi.fn(),
      readyState: 1,
    })) as unknown as typeof WebSocket;
    mockAllRoutes();
  });

  it("renders Transformer Health page with explanation", async () => {
    renderRoute("/health");
    expect(await screen.findByText(/Critical overheating on T2/i)).toBeInTheDocument();
  });

  it("renders AI Predictions page with hybrid ML label and recommendation", async () => {
    renderRoute("/predictions");
    expect(await screen.findByText(/HYBRID_RULE_AND_SKLEARN_IF/i)).toBeInTheDocument();
    expect(screen.getByText(/Reduce load immediately/i)).toBeInTheDocument();
  });

  it("filters and acknowledges alerts in AlertsPage", async () => {
    const postSpy = vi.spyOn(api, "post").mockResolvedValue({
      status: "acknowledged",
      alert: { ...alertSample, status: "ACKNOWLEDGED" },
    });

    renderRoute("/alerts");
    const row = await screen.findByText("ALT-9988AABB");
    fireEvent.click(row);

    const panel = await screen.findByTestId("alert-details-panel");
    expect(panel).toHaveTextContent("Critical Temperature on T2");

    fireEvent.click(screen.getByRole("button", { name: /Acknowledge/i }));
    await waitFor(() => {
      expect(postSpy).toHaveBeenCalledWith("/api/v1/alerts/7/acknowledge");
    });
  });

  it("renders Sensor Analytics and Historical Data pages", async () => {
    renderRoute("/analytics");
    expect(await screen.findByRole("heading", { name: "Sensor Analytics" })).toBeInTheDocument();
    expect(screen.getByText("72.5°C")).toBeInTheDocument();

    renderRoute("/history");
    expect(await screen.findByRole("heading", { name: "Historical Telemetry Data" })).toBeInTheDocument();
  });

  it("renders Reports page and downloads PDF", async () => {
    const dlSpy = vi.spyOn(api, "download").mockResolvedValue(new Blob(["%PDF-1.4"], { type: "application/pdf" }));
    renderRoute("/reports");
    expect(await screen.findByText("Engineering Reports")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Download PDF Report/i }));
    await waitFor(() => expect(dlSpy).toHaveBeenCalled());
  });

  it("renders Devices and Settings pages", async () => {
    renderRoute("/devices");
    expect(await screen.findByText(/Device & Sensor Management/i)).toBeInTheDocument();

    renderRoute("/settings");
    expect(await screen.findByText(/System Settings & Simulation/i)).toBeInTheDocument();
  });
});
