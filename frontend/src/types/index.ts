export type UserRole = "ADMIN" | "ENGINEER" | "VIEWER";

export interface User {
  id: number;
  username: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in_minutes: number;
  user: User;
}

export type DataSource = "HARDWARE" | "SIMULATION";
export type OperatingMode = "LIVE HARDWARE" | "SIMULATION MODE" | "DISCONNECTED";

export interface TelemetryReading {
  id: number;
  transformer_id: number;
  transformer_code?: string;
  device_id: number;
  device_code?: string;
  message_id?: string | null;
  timestamp_utc: string;
  received_at_utc: string;
  data_source: DataSource;
  voltage_secondary_v: number | null;
  voltage_primary_est_v: number | null;
  t1_c: number | null;
  t2_c: number | null;
  t3_c: number | null;
  t4_c: number | null;
  avg_temp_c: number | null;
  max_temp_c: number | null;
  max_temp_sensor: string | null;
  comm_protocol: string;
  rssi: number | null;
  snr: number | null;
  is_valid: boolean;
}

export interface TelemetryHistoryResponse {
  items: TelemetryReading[];
  total: number;
  page: number;
  page_size: number;
  summary: {
    avg_voltage: number | null;
    min_voltage: number | null;
    max_voltage: number | null;
    avg_temperature: number | null;
    min_temperature: number | null;
    max_temperature: number | null;
  };
}

export interface TransformerConfig {
  id: number;
  transformer_code: string;
  name: string;
  location: string;
  transformer_type: string;
  nominal_primary_voltage: number;
  nominal_secondary_voltage: number;
  voltage_min_v: number;
  voltage_max_v: number;
  voltage_critical_min_v: number;
  voltage_critical_max_v: number;
  temp_warning_c: number;
  temp_critical_c: number;
  temp_differential_warning_c: number;
  is_active: boolean;
  updated_at: string;
}

export interface HealthSnapshot {
  id: number;
  transformer_id: number;
  timestamp_utc: string;
  data_source: DataSource;
  overall_score: number;
  condition: "NORMAL" | "WARNING" | "CRITICAL" | "OFFLINE";
  category: "Excellent" | "Good" | "Warning" | "Critical" | "Severe";
  voltage_score: number;
  thermal_score: number;
  sensor_score: number;
  communication_score: number;
  trend_score: number;
  fault_risk_level: string;
  explanation: string;
  factors: string[];
}

export interface TransformerHealthBundle {
  transformer: TransformerConfig;
  current_health: HealthSnapshot | null;
  history: HealthSnapshot[];
  active_mode: OperatingMode;
}

export interface AlertItem {
  id: number;
  alert_code: string;
  transformer_id: number;
  device_id: number | null;
  sensor_code: string | null;
  category: string;
  severity: "INFO" | "WARNING" | "CRITICAL";
  title: string;
  description: string;
  current_value: number | null;
  threshold_value: number | null;
  unit: string | null;
  recommended_action: string;
  data_source: DataSource;
  status: "ACTIVE" | "ACKNOWLEDGED" | "RESOLVED";
  occurrence_count: number;
  first_triggered_at: string;
  last_triggered_at: string;
  acknowledged_by: number | null;
  acknowledged_at: string | null;
  resolved_at: string | null;
}

export interface AlertListResponse {
  items: AlertItem[];
  total: number;
  active_count: number;
  warning_count: number;
  critical_count: number;
}

export interface PredictionItem {
  id: number;
  transformer_id: number;
  reading_id: number | null;
  timestamp_utc: string;
  data_source: DataSource;
  inference_engine: string;
  is_ml_model_used: boolean;
  data_sufficiency: "SUFFICIENT" | "INSUFFICIENT_DATA";
  risk_level: "Low" | "Moderate" | "High" | "Critical";
  risk_score: number;
  detected_anomalies: string[];
  contributing_sensors: string[];
  reasoning: string;
  recommended_action: string;
  model_version: string;
}

export interface PredictionBundle {
  latest: PredictionItem | null;
  history: PredictionItem[];
  model_disclaimer: string;
}

export interface DeviceItem {
  id: number;
  device_code: string;
  transformer_id: number;
  device_type: string;
  name: string;
  firmware_version: string | null;
  lora_module_id: string | null;
  status: "ONLINE" | "OFFLINE" | "DISABLED";
  is_enabled: boolean;
  last_heartbeat_at: string | null;
  last_packet_at: string | null;
  packet_count: number;
  packet_loss_count: number;
  last_rssi: number | null;
  last_snr: number | null;
  created_at: string;
  updated_at: string;
}

export interface SensorItem {
  id: number;
  sensor_code: string;
  transformer_id: number;
  device_id: number;
  sensor_type: string;
  location_label: string;
  unit: string;
  calibration_offset: number;
  calibration_scale: number;
  calibration_note: string | null;
  warning_threshold: number | null;
  critical_threshold: number | null;
  status: string;
  last_reading_value: number | null;
  max_recorded_value: number | null;
  last_reading_at: string | null;
  is_enabled: boolean;
}

export interface DeviceManagementResponse {
  devices: DeviceItem[];
  sensors: SensorItem[];
  remote_ota_supported: boolean;
  remote_ota_note: string;
}

export type SimulationScenario =
  | "normal"
  | "overheating"
  | "overvoltage"
  | "undervoltage"
  | "sensor_failure"
  | "communication_failure"
  | "multiple_abnormal";

export interface SimulationStatus {
  running: boolean;
  scenario: SimulationScenario;
  speed: number;
  tick_count: number;
  last_tick_at: string | null;
  transformer_code: string;
  mode: OperatingMode;
}

export interface SystemStatus {
  status: string;
  timestamp_utc: string;
  display_timezone: string;
  database_connected: boolean;
  mqtt: {
    enabled: boolean;
    connected: boolean;
    broker_host: string;
    broker_port: number;
    topic: string;
    messages_received: number;
    messages_rejected: number;
    last_error: string | null;
  };
  websocket_clients: number;
  active_mode: OperatingMode;
  simulation_running: boolean;
  devices_online: number;
  devices_total: number;
}
