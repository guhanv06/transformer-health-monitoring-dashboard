import React from "react";
import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { AppRoutes } from "../App";
import { api } from "../services/api";
import { User } from "../types";

const mockUserAdmin = {
  id: 1,
  username: "admin",
  email: "admin@transformer-iot.local",
  full_name: "System Administrator",
  role: "ADMIN" as const,
  is_active: true,
  created_at: "2026-12-22T00:00:00Z",
};

const mockUserViewer = {
  ...mockUserAdmin,
  id: 3,
  username: "viewer",
  role: "VIEWER" as const,
};

const mockReading = {
  id: 10,
  transformer_id: 1,
  transformer_code: "TR-001",
  device_id: 1,
  device_code: "ESP32-001",
  message_id: "msg-1",
  timestamp_utc: "2026-12-22T04:00:00Z",
  received_at_utc: "2026-12-22T04:00:01Z",
  data_source: "SIMULATION" as const,
  voltage_secondary_v: 6.08,
  voltage_primary_est_v: 233.1,
  t1_c: 41.2,
  t2_c: 56.5,
  t3_c: null,
  t4_c: 32.1,
  avg_temp_c: 43.27,
  max_temp_c: 56.5,
  max_temp_sensor: "T2",
  comm_protocol: "LoRa",
  rssi: -76,
  snr: 8.2,
  is_valid: true,
};

const mockHealthBundle = {
  transformer: {
    id: 1,
    transformer_code: "TR-001",
    name: "Distribution Transformer Unit 01",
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
    data_source: "SIMULATION" as const,
    overall_score: 72.5,
    condition: "WARNING" as const,
    category: "Warning" as const,
    voltage_score: 95,
    thermal_score: 74,
    sensor_score: 80,
    communication_score: 100,
    trend_score: 90,
    fault_risk_level: "Moderate",
    explanation: "Transformer health has decreased because Temperature Sensor T2 exceeded its configured warning threshold.",
    factors: ["T2 warning"],
  },
  history: [],
  active_mode: "SIMULATION MODE" as const,
};

const mockAlerts = {
  items: [
    {
      id: 1,
      alert_code: "ALT-1234ABCD",
      transformer_id: 1,
      device_id: 1,
      sensor_code: "T2",
      category: "HIGH_TEMPERATURE",
      severity: "WARNING" as const,
      title: "High Temperature Warning on T2",
      description: "Temperature Sensor T2 reached 56.5°C",
      current_value: 56.5,
      threshold_value: 55,
      unit: "°C",
      recommended_action: "Inspect transformer zone T2",
      data_source: "SIMULATION" as const,
      status: "ACTIVE" as const,
      occurrence_count: 1,
      first_triggered_at: "2026-12-22T04:00:00Z",
      last_triggered_at: "2026-12-22T04:00:00Z",
      acknowledged_by: null,
      acknowledged_at: null,
      resolved_at: null,
    },
  ],
  total: 1,
  active_count: 1,
  warning_count: 1,
  critical_count: 0,
};

const mockDevices = {
  devices: [
    {
      id: 1,
      device_code: "ESP32-001",
      transformer_id: 1,
      device_type: "ESP32",
      name: "ESP32 Edge Acquisition Node #1",
      firmware_version: "v1.4.2-edge-ai",
      lora_module_id: "SX1278-LORA-01",
      status: "ONLINE" as const,
      is_enabled: true,
      last_heartbeat_at: "2026-12-22T04:00:00Z",
      last_packet_at: "2026-12-22T04:00:00Z",
      packet_count: 15,
      packet_loss_count: 0,
      last_rssi: -76,
      last_snr: 8.2,
      created_at: "2026-12-22T00:00:00Z",
      updated_at: "2026-12-22T04:00:00Z",
    },
  ],
  sensors: [
    { id: 1, sensor_code: "T1", transformer_id: 1, device_id: 1, sensor_type: "TEMPERATURE", location_label: "Primary Winding", unit: "°C", calibration_offset: 0, calibration_scale: 1, calibration_note: "OK", warning_threshold: 55, critical_threshold: 70, status: "ONLINE", last_reading_value: 41.2, max_recorded_value: 42.0, last_reading_at: "2026-12-22T04:00:00Z", is_enabled: true },
    { id: 2, sensor_code: "T2", transformer_id: 1, device_id: 1, sensor_type: "TEMPERATURE", location_label: "Core", unit: "°C", calibration_offset: 0, calibration_scale: 1, calibration_note: "OK", warning_threshold: 55, critical_threshold: 70, status: "WARNING", last_reading_value: 56.5, max_recorded_value: 56.5, last_reading_at: "2026-12-22T04:00:00Z", is_enabled: true },
    { id: 3, sensor_code: "T3", transformer_id: 1, device_id: 1, sensor_type: "TEMPERATURE", location_label: "Secondary", unit: "°C", calibration_offset: 0, calibration_scale: 1, calibration_note: "OK", warning_threshold: 55, critical_threshold: 70, status: "OFFLINE", last_reading_value: null, max_recorded_value: 40.0, last_reading_at: null, is_enabled: true },
    { id: 4, sensor_code: "T4", transformer_id: 1, device_id: 1, sensor_type: "TEMPERATURE", location_label: "Ambient", unit: "°C", calibration_offset: 0, calibration_scale: 1, calibration_note: "OK", warning_threshold: 50, critical_threshold: 65, status: "ONLINE", last_reading_value: 32.1, max_recorded_value: 33.0, last_reading_at: "2026-12-22T04:00:00Z", is_enabled: true },
    { id: 5, sensor_code: "V1", transformer_id: 1, device_id: 1, sensor_type: "VOLTAGE", location_label: "6V Secondary", unit: "V", calibration_offset: 0, calibration_scale: 1, calibration_note: "ZMPT101B 6V", warning_threshold: 6.6, critical_threshold: 7.0, status: "ONLINE", last_reading_value: 6.08, max_recorded_value: 6.12, last_reading_at: "2026-12-22T04:00:00Z", is_enabled: true },
  ],
  remote_ota_supported: false,
  remote_ota_note: "Remote OTA disabled",
};

function setupMockApi(userObj: User = mockUserAdmin) {
  vi.spyOn(api, "get").mockImplementation(async (path: string) => {
    if (path.startsWith("/api/v1/auth/me")) return userObj;
    if (path.startsWith("/api/v1/telemetry/latest")) return mockReading;
    if (path.startsWith("/api/v1/telemetry/history")) {
      return {
        items: [mockReading],
        total: 1,
        page: 1,
        page_size: 100,
        summary: {
          avg_voltage: 6.08,
          min_voltage: 6.08,
          max_voltage: 6.08,
          avg_temperature: 43.27,
          min_temperature: 32.1,
          max_temperature: 56.5,
        },
      };
    }
    if (path.startsWith("/api/v1/transformer/health")) return mockHealthBundle;
    if (path.startsWith("/api/v1/alerts")) return mockAlerts;
    if (path.startsWith("/api/v1/predictions")) {
      return {
        latest: {
          id: 1,
          transformer_id: 1,
          reading_id: 10,
          timestamp_utc: "2026-12-22T04:00:00Z",
          data_source: "SIMULATION",
          inference_engine: "RULE_BASED_V1",
          is_ml_model_used: false,
          data_sufficiency: "INSUFFICIENT_DATA",
          risk_level: "Moderate",
          risk_score: 22,
          detected_anomalies: ["High Temperature Warning (T2: 56.5°C)"],
          contributing_sensors: ["T2"],
          reasoning: "Rule-based detection flagged T2.",
          recommended_action: "Inspect cooling on T2.",
          model_version: "rule-based-v1.0.0",
        },
        history: [],
        model_disclaimer: "Rule-based vs ML disclaimer",
      };
    }
    if (path.startsWith("/api/v1/devices")) return mockDevices;
    if (path.startsWith("/api/v1/simulation/status")) {
      return {
        running: true,
        scenario: "overheating",
        speed: 1,
        tick_count: 3,
        last_tick_at: "2026-12-22T04:00:00Z",
        transformer_code: "TR-001",
        mode: "SIMULATION MODE",
      };
    }
    if (path.startsWith("/api/v1/system/status")) {
      return {
        status: "healthy",
        timestamp_utc: "2026-12-22T04:00:00Z",
        display_timezone: "Asia/Kolkata",
        database_connected: true,
        mqtt: { enabled: false, connected: false, broker_host: "localhost", broker_port: 1883, topic: "t", messages_received: 0, messages_rejected: 0, last_error: null },
        websocket_clients: 1,
        active_mode: "SIMULATION MODE",
        simulation_running: true,
        devices_online: 1,
        devices_total: 1,
      };
    }
    return {};
  });
}

describe("Dashboard Core, Navigation, KPIs, and Live Sensors", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
    // Mock WebSocket cleanly
    globalThis.WebSocket = vi.fn().mockImplementation(() => ({
      send: vi.fn(),
      close: vi.fn(),
      readyState: 1,
    })) as unknown as typeof WebSocket;
  });

  it("renders login page and handles authentication failure", async () => {
    vi.spyOn(api, "post").mockRejectedValueOnce(new Error("Invalid username or password"));
    render(
      <MemoryRouter initialEntries={["/login"]}>
        <AppRoutesWithProviders />
      </MemoryRouter>
    );
    fireEvent.change(screen.getByLabelText(/Operator Username/i), { target: { value: "admin" } });
    fireEvent.change(screen.getByLabelText(/Password/i), { target: { value: "wrong" } });
    fireEvent.click(screen.getByRole("button", { name: /Sign In/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(/Invalid username or password/i);
  });

  it("renders overview dashboard, primary and advanced nav links, KPI cards, and simulation controls", async () => {
    localStorage.setItem("thm_access_token", "fake-jwt");
    setupMockApi(mockUserAdmin);

    render(
      <MemoryRouter initialEntries={["/overview"]}>
        <AppRoutesWithProviders />
      </MemoryRouter>
    );

    expect(await screen.findByText("Transformer Overview")).toBeInTheDocument();
    expect(screen.getByTestId("operating-mode-badge")).toHaveTextContent("SIMULATION MODE");

    fireEvent.click(screen.getByText("Advanced tools"));
    // Navigation remains available under primary and advanced groups
    for (const label of [
      "Overview",
      "Live Monitoring",
      "Transformer Health",
      "AI Predictions",
      "Sensor Analytics",
      "Alerts & Notifications",
      "Historical Data",
      "Reports",
      "Device Management",
      "Settings",
    ]) {
      expect(screen.getByRole("link", { name: new RegExp(label, "i") })).toBeInTheDocument();
    }

    // KPI values (6V secondary & peak sensor T2)
    expect(screen.getByText("6.08")).toBeInTheDocument();
    expect(screen.getByText("T2")).toBeInTheDocument();
    expect(screen.getByText("Single Phase")).toBeInTheDocument();
  });

  it("displays 'Sensor offline' and 'No data' for missing sensors on Live Monitoring page", async () => {
    localStorage.setItem("thm_access_token", "fake-jwt");
    setupMockApi(mockUserAdmin);

    render(
      <MemoryRouter initialEntries={["/live"]}>
        <AppRoutesWithProviders />
      </MemoryRouter>
    );

    expect(await screen.findByText("Live Sensor Monitoring")).toBeInTheDocument();
    const t3Card = screen.getByTestId("sensor-card-T3");
    expect(t3Card).toHaveTextContent("Sensor offline");
    expect(t3Card).toHaveTextContent("No data");
    expect(screen.getByTestId("sensor-card-V1")).toHaveTextContent("6.080 V");
  });

  it("enforces read-only viewer role on simulation controls", async () => {
    localStorage.setItem("thm_access_token", "fake-jwt");
    setupMockApi(mockUserViewer);

    render(
      <MemoryRouter initialEntries={["/overview"]}>
        <AppRoutesWithProviders />
      </MemoryRouter>
    );

    expect(await screen.findByText(/Read-only viewer role/i)).toBeInTheDocument();
  });

  it("displays API error banner when backend fails", async () => {
    localStorage.setItem("thm_access_token", "fake-jwt");
    vi.spyOn(api, "get").mockImplementation(async (path: string) => {
      if (path.startsWith("/api/v1/auth/me")) return mockUserAdmin;
      throw new Error("Backend unavailable");
    });

    render(
      <MemoryRouter initialEntries={["/overview"]}>
        <AppRoutesWithProviders />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Backend unavailable/i)).toBeInTheDocument();
    });
  });
});

import { AuthProvider } from "../context/AuthContext";

const AppRoutesWithProviders: React.FC = () => (
  <AuthProvider>
    <AppRoutes />
  </AuthProvider>
);
