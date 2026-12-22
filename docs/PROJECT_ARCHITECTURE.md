# Project Architecture

## 1. High-Level System Topology

```
[Physical Hardware Path]
  ESP32 (4x Temp T1-T4 + ZMPT101B 6V AC Secondary Voltage V1)
    ──(LoRa RF)──▶ LoRa Gateway ──(MQTT: transformer/{id}/telemetry  OR  HTTP POST /api/v1/telemetry)──┐
                                                                                                         ▼
[Dev/Demo Path]                                                                               [FastAPI Backend]
  SimulationEngine (daemon thread, 7 scenarios) ────────────────────────────────────────────▶ TelemetryPipelineService
                                                                                                  │
       ┌──────────────────────────────────┬───────────────────────────────────┬───────────────────┴───────────────────┐
       ▼                                  ▼                                   ▼                                       ▼
[SQLAlchemy ORM]              [HealthScoringService]              [HybridScikitLearnEngine]                 [AlertService + WS]
 (SQLite dev / PG prod)        Weighted 0-100 Score                Rules + IsolationForest                   Deduplicated Alerts
  11 normalized tables          & factor explanation                (>=30 baseline samples)                   & /ws/telemetry push
                                                                                                                      │
                                                                                                                      ▼
                                                                                                           [React + Vite SCADA UI]
                                                                                                            10 Operational Views
```

---

## 2. Backend Module Map (`backend/app/`)

| Layer | File | Key Symbols & Responsibilities |
| :--- | :--- | :--- |
| **App Lifecycle & WS** | `main.py` | `lifespan`, `_heartbeat_loop`, `telemetry_websocket` (`/ws/telemetry`), `add_security_headers`, `health_probe` (`/health`) |
| **Core Config & DB** | `core/config.py`, `core/database.py` | `Settings`, `get_settings`, `Base`, `engine`, `SessionLocal`, `get_db` |
| **Security & Limits** | `core/security.py`, `core/rate_limit.py`, `api/deps.py` | `hash_password`, `verify_password`, `create_access_token`, `decode_access_token`, `SlidingWindowRateLimiter`, `require_roles`, `verify_device_or_operator_auth` |
| **MQTT Ingestor** | `mqtt/mqtt_client.py` | `MQTTIngestor` (`start`, `stop`, `process_raw_message`, `mqtt_ingestor`) |
| **Unified Pipeline** | `services/telemetry_pipeline.py` | `TelemetryPipelineService.process_telemetry` (validation, dedup, calibration, 6V->230V eq, DB, health, AI, alerts, WS broadcast) |
| **Health & Alerts** | `services/health_service.py`, `services/alert_service.py`, `services/connectivity_monitor.py` | `HealthScoringService.evaluate`, `AlertService.evaluate_reading_alerts`, `check_device_heartbeats` |
| **AI Inference** | `ai/anomaly_engine.py` | `BaseInferenceEngine`, `RuleBasedAnomalyEngine`, `HybridScikitLearnEngine` |
| **Reports & Seed** | `services/report_service.py`, `services/seed_service.py` | `ReportService` (`build_report_data`, `generate_csv`, `generate_pdf`), `seed_initial_data` |
| **Simulation** | `simulation/engine.py` | `SimulationEngine` (`start`, `stop`, `reset`, `step_once`, `status`) |
| **Repositories** | `repositories/telemetry_repo.py`, `repositories/alert_repo.py` | `TelemetryRepository`, `AlertRepository` |
| **API Routers** | `api/*.py` | `auth`, `telemetry`, `transformer`, `alerts`, `predictions`, `devices`, `simulation`, `reports`, `system` |

---

## 3. Frontend Module Map (`frontend/src/`)

| Layer | File | Responsibilities |
| :--- | :--- | :--- |
| **Entry & Routing** | `main.tsx`, `App.tsx` | `ErrorBoundary`, `ProtectedRoute`, `AppRoutes` with `React.lazy` route splitting |
| **Contexts** | `context/AuthContext.tsx`, `context/TelemetryContext.tsx` | JWT session hydration, RBAC flags (`isAdmin`, `canOperate`), REST hydration, WebSocket live subscription + backoff reconnect |
| **API Client & Utils** | `services/api.ts`, `utils/formatters.ts`, `types/index.ts` | Typed `fetch` wrapper, `getWebSocketUrl`, `Asia/Kolkata` (`IST`) formatters, null-safe metric formatting |
| **Layout & Shared UI** | `layouts/DashboardLayout.tsx`, `components/*.tsx` | Sidebar (10 nav items), TopBar (mode badge, WS status, IST clock, alert bell), `HealthGauge`, `StatusBadge`, `SimulationBanner` |
| **Pages** | `pages/*.tsx` | `LoginPage`, `OverviewPage`, `LiveMonitoringPage`, `TransformerHealthPage`, `AiPredictionsPage`, `SensorAnalyticsPage`, `AlertsPage`, `HistoricalDataPage`, `ReportsPage`, `DevicesPage`, `SettingsPage` |

---

## 4. Database Schema Overview (`11 Tables`)

1. `users` — Operator accounts (`ADMIN`, `ENGINEER`, `VIEWER`), `bcrypt` hashes.
2. `transformers` — Asset metadata and configurable voltage/temperature thresholds (`TR-001`, 230V/6V).
3. `devices` — ESP32 & LoRa gateway nodes (`ESP32-001`), packet counts, RSSI/SNR, heartbeat timestamps.
4. `sensors` — `T1`–`T4` temperature channels and `V1` secondary voltage sensor with calibration coefficients.
5. `telemetry_readings` — UTC-indexed sensor readings tagged by `data_source` (`HARDWARE` vs `SIMULATION`) and `message_id`.
6. `transformer_health_history` — Time-series health scores (`0–100`), sub-scores, condition, and factor explanations.
7. `alerts` — Deduplicated fault/connectivity alerts with occurrence count, acknowledgement, and resolution metadata.
8. `predictions` — Explainable anomaly predictions with engine label (`RULE_BASED_V1` / `HYBRID_RULE_AND_SKLEARN_IF`).
9. `maintenance_records` — Maintenance schedule table (schema present; API/UI planned).
10. `system_settings` — Runtime configuration key-value store.
11. `audit_logs` — Security and operational action trail.
