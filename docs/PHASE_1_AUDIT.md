# Phase 1: Codebase Audit & Verification Report

**Audit Date:** 2026-12-22  
**Scope:** Full read-only architectural, functional, security, test, and deployment audit of `backend/`, `frontend/`, `infrastructure/`, and root configurations.

---

## 1. Executive Summary

The repository implements an end-to-end **AI-Based Transformer Health Monitoring & Predictive Maintenance Dashboard** with a React/TypeScript/Vite frontend (`frontend/`) and a FastAPI/SQLAlchemy/Scikit-learn backend (`backend/`). Core telemetry ingestion (REST + MQTT), validation, 6V-secondary/230V-primary voltage differentiation, health scoring, explainable anomaly detection, alert deduplication, WebSocket broadcasting, PDF/CSV reporting, and RBAC authentication are functional and covered by automated tests.

However, several **production-readiness, hardware-isolation, security, and deployment gaps** were identified (detailed below and in [KNOWN_ISSUES.md](KNOWN_ISSUES.md)) that must be addressed cleanly in subsequent controlled phases before production deployment with physical ESP32/LoRa hardware.

---

## 2. Module-by-Module Inspection

### 2.1 Backend Architecture & Startup
- **Entrypoint & Lifespan**: [backend/app/main.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/main.py)
  - `lifespan(app)` binds `ws_manager.set_event_loop(asyncio.get_running_loop())`, invokes `Base.metadata.create_all(bind=engine)`, runs `seed_initial_data(db)`, starts `mqtt_ingestor.start()`, and launches `_heartbeat_loop()`.
  - Security headers middleware `add_security_headers` sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: strict-origin-when-cross-origin`.
  - Routers mounted under `/api/v1`: `auth`, `telemetry`, `transformer`, `alerts`, `predictions`, `devices`, `simulation`, `reports`, `system`.
- **Configuration**: [backend/app/core/config.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/core/config.py)
  - Uses `pydantic_settings.BaseSettings` (`Settings`, `get_settings()`).
  - **Gap**: No `SIMULATION_ENABLED` / `ALLOW_SIMULATION` setting exists to disable simulation endpoints in production (`APP_ENV=production`).
  - **Gap**: Default development secrets (`SECRET_KEY`, `DEVICE_INGESTION_API_KEY`, `DEFAULT_*_PASSWORD`) have fallback string literals without a production startup guard rejecting default secrets when `APP_ENV=production`.

### 2.2 Database Layer
- **Engine & Sessions**: [backend/app/core/database.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/core/database.py) (`_create_db_engine`, `SessionLocal`, `get_db`). Configures SQLite WAL + foreign keys for local dev, or PostgreSQL pooling (`pool_size=10, max_overflow=20`).
- **ORM Models (11 tables)**: [backend/app/models/__init__.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/models/__init__.py) exports `User`, `Transformer`, `Device`, `Sensor`, `TelemetryReading`, `TransformerHealthHistory`, `Alert`, `Prediction`, `MaintenanceRecord`, `SystemSetting`, `AuditLog`.
- **Migrations**: [backend/migrations/versions/a6bf810d3707_initial_schema.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/migrations/versions/a6bf810d3707_initial_schema.py) creates all 11 tables and composite indexes (`ix_telemetry_transformer_ts`, `ix_telemetry_source_ts`, `ix_health_transformer_ts`, `ix_alerts_status_severity`, `ix_predictions_transformer_ts`).
- **Incomplete Feature**: `MaintenanceRecord` ([system.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/models/system.py)) exists in the schema, but no CRUD API routes or frontend UI exist for maintenance records.
- **Incomplete Retention**: `telemetry_retention_days` (`90`) is seeded in `system_settings` ([seed_service.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/services/seed_service.py)), but no scheduled purge/archival task enforces it.

### 2.3 MQTT, LoRa & ESP32 Telemetry Ingestion
- **MQTT Subscriber**: [backend/app/mqtt/mqtt_client.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/mqtt/mqtt_client.py) (`MQTTIngestor`)
  - `start()` connects asynchronously via `paho-mqtt` (`CallbackAPIVersion.VERSION2`), runs `client.loop_start()` background thread, configures `reconnect_delay_set(min_delay=2, max_delay=30)`, and subscribes to `transformer/+/telemetry` (`QoS 1`).
  - `process_raw_message(topic, payload_bytes, db)` parses JSON, infers `transformer_id` from `topic` if omitted, validates via `TelemetryIngestRequest`, and passes `data_source="HARDWARE"` into `TelemetryPipelineService.process_telemetry`.
  - **Gaps**: No TLS/SSL configuration (`client.tls_set()`) for managed cloud MQTT brokers on port `8883`; `infrastructure/mqtt/mosquitto.conf` allows anonymous connections (`allow_anonymous true`).
- **REST Fallback**: `POST /api/v1/telemetry` in [backend/app/api/telemetry.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/api/telemetry.py) (`ingest_telemetry`) enforces `verify_device_or_operator_auth` and `enforce_rate_limit`, and processes packets with `data_source="HARDWARE"`.
- **Schema Validation**: [backend/app/schemas/telemetry.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/schemas/telemetry.py) (`TelemetryIngestRequest`, `TemperaturesPayload`, `CommunicationPayload`) rejects `NaN`/`Inf`, bounds voltage to `[0.0, 25.0]` V and temperature to `[-40.0, 200.0]` °C, normalizes timestamps to UTC, and rejects timestamps >5 minutes in the future.
  - **Gap**: Hardware payloads missing an explicit `timestamp` (e.g., ESP32 nodes without NTP/RTC) fail Pydantic validation instead of optionally accepting gateway/server receive timestamps or flagging an invalid reading row (`is_valid=False`).

### 2.4 Unified Processing Pipeline & Hardware vs. Simulation Separation
- **Pipeline**: [backend/app/services/telemetry_pipeline.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/services/telemetry_pipeline.py) (`TelemetryPipelineService.process_telemetry`)
  - Deduplicates via `message_id` and `(device_id, timestamp_utc, data_source)`.
  - Applies per-sensor `calibration_scale` and `calibration_offset`.
  - Computes `voltage_primary_est_v` separately from measured `voltage_secondary_v`.
  - **Critical Isolation Bug**: `process_telemetry` mutates the shared `Device` (`ESP32-001`) and `Sensor` (`T1..T4`, `V1`) rows (`status`, `last_heartbeat_at`, `packet_count`, `last_reading_value`, `max_recorded_value`) for **both** `data_source == "HARDWARE"` and `data_source == "SIMULATION"`. Consequently:
    1. Simulation ticks overwrite live hardware sensor metadata and increment `ESP32-001.packet_count`.
    2. In `SimulationEngine.status()` ([engine.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/simulation/engine.py)), after simulation stops, if `ESP32-001.status` is still `"ONLINE"` from simulation and any prior `HARDWARE` reading exists in DB, `mode` can falsely report `"LIVE HARDWARE"`.

### 2.5 WebSocket Implementation
- **Server**: `@app.websocket("/ws/telemetry")` in [backend/app/main.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/main.py) + `WebSocketManager` in [backend/app/services/websocket_manager.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/services/websocket_manager.py).
  - Supports multi-client broadcast via `Set[WebSocket]` and cross-thread dispatch (`broadcast_from_thread` via `asyncio.run_coroutine_threadsafe`).
  - **Gap**: JWT token is passed via URL query string (`?token=...`), which exposes tokens in server/proxy access logs.
- **Client**: [frontend/src/context/TelemetryContext.tsx](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/frontend/src/context/TelemetryContext.tsx) auto-reconnects with exponential backoff and sends `"ping"` every 20s.
  - **Performance Gap**: On every `telemetry_update` WebSocket message, `TelemetryContext` calls `refreshAll()`, firing 8 parallel HTTP `GET` requests rather than merging the streamed `reading`/`health`/`prediction` payload directly.

### 2.6 AI & Health Scoring Modules
- **Health Scoring**: `HealthScoringService.evaluate` in [backend/app/services/health_service.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/services/health_service.py) computes weighted scores and transparent factor explanations; returns `OFFLINE` when all sensors report `None`.
- **Anomaly Detection**: [backend/app/ai/anomaly_engine.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/ai/anomaly_engine.py)
  - `RuleBasedAnomalyEngine` checks high/critical temp, sudden spikes, sustained rises, inter-sensor thermal differential, over/undervoltage, voltage fluctuation, and missing sensors; emits `INSUFFICIENT_DATA` if `< 5` samples.
  - `HybridScikitLearnEngine` fits an unsupervised `IsolationForest` on up to 120 recent complete samples once `>= 30` samples exist.
  - **Performance Note**: `IsolationForest(n_estimators=60).fit(X_train)` runs synchronously on every ingested packet once `>= 30` readings exist; at higher ingestion rates this adds CPU overhead per packet.

### 2.7 Authentication, RBAC & Security
- **Auth & Hashing**: [backend/app/core/security.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/core/security.py) uses `bcrypt` (12 rounds) and `PyJWT` (`HS256`), plus `hmac.compare_digest` for device key checks.
- **RBAC**: [backend/app/api/deps.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/api/deps.py) enforces `ADMIN`, `ENGINEER`, and `VIEWER` roles.
- **Security Weaknesses Identified**:
  1. `SlidingWindowRateLimiter` ([rate_limit.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/core/rate_limit.py)) only wraps `/auth/login` and `POST /telemetry` (unused on other endpoints despite `RATE_LIMIT_REQUESTS_PER_MINUTE` in `config.py`), and uses `request.client.host` without trusted `X-Forwarded-For` handling behind reverse proxies.
  2. `GET /api/v1/system/status` ([system.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/api/system.py)) has no authentication dependency, exposing MQTT broker host/port/topic and device counts publicly.
  3. Device ingestion shares a single global `DEVICE_INGESTION_API_KEY` rather than per-device API keys stored hashed in `devices`.
  4. `seed_initial_data` seeds default demo accounts in all environments unless explicitly disabled.

### 2.8 Frontend Architecture & Build
- **Structure**: React 18 + TypeScript + Vite + Tailwind CSS + Recharts + React Router v6 (`frontend/src/`).
- **All 10 Navigation Views Implemented**: `OverviewPage`, `LiveMonitoringPage`, `TransformerHealthPage`, `AiPredictionsPage`, `SensorAnalyticsPage`, `AlertsPage`, `HistoricalDataPage`, `ReportsPage`, `DevicesPage`, `SettingsPage`, plus `LoginPage`.
- **Null/Offline Integrity**: `LiveMonitoringPage` displays `"Sensor offline"` / `"No data"` when `t1_c..t4_c` or `voltage_secondary_v` are `null`.
- **Minimal Blocking Fix Applied During Phase 1 Verification**:
  - Running `npm run build` (`tsc -b && vite build`) initially failed because `frontend/tsconfig.json` includes `src/tests/`, where `global` (without `@types/node`) and an un-annotated `setupMockApi(userObj = mockUserAdmin)` caused 4 TypeScript errors.
  - Applied minimal test-only typing fixes in `frontend/src/tests/setup.ts` (`globalThis`), `frontend/src/tests/dashboard.test.tsx` (`globalThis`, `userObj: User`), and `frontend/src/tests/pages.test.tsx` (`globalThis`). No application source files were altered.

### 2.9 Deployment Blockers
- `backend/Procfile`, `frontend/vercel.json`, and `render.yaml` exist in the workspace as **0-byte empty files**.
- FastAPI backend is stateful (WebSockets + MQTT thread + heartbeat loop + simulation thread) and **cannot** run on Vercel Serverless Functions; only `frontend/` is Vercel-compatible.

---

## 3. Phase 1 Verification Results

| Check | Command | Result | Details |
| :--- | :--- | :--- | :--- |
| **Backend Tests & Coverage** | `cd backend; .\.venv\Scripts\pytest.exe -v --cov=app --cov-report=term-missing` | **PASSED (23/23)** | **87% total statement coverage** across unit, integration, mocked MQTT, performance, and security suites (`45.68s`). |
| **Frontend Build** | `cd frontend; npm run build` | **PASSED** | `tsc -b && vite build` succeeded after minimal test-file TypeScript fix (`globalThis` + `User` type). |
| **Frontend Tests & Coverage** | `cd frontend; npm run test:coverage` | **PASSED (11/11)** | **83.26% statement/line coverage** across `dashboard.test.tsx` and `pages.test.tsx` (`10.41s`). |
| **Telemetry Data Flow** | In-process `TestClient` REST + `MQTTIngestor` -> DB -> `/ws/telemetry` | **VERIFIED** | `POST /api/v1/telemetry` (`201 Created`) and `MQTTIngestor.process_raw_message` both persisted to DB and emitted `telemetry_update` frames over WebSocket (`6.07 V / 99.5` and `6.09 V / 99.3`). |
| **Production Hardware-Only Config** | Inspection of `config.py`, `simulation.py`, `seed_service.py` | **PARTIAL / NEEDS PHASE 2 HARDENING** | Hardware `data_source="HARDWARE"` is isolated in `telemetry_readings`, `health`, `alerts`, and `predictions`, **but** simulation cannot yet be disabled via env flag (`SIMULATION_ENABLED`), and `Device`/`Sensor` rows are shared across sources. |

---

## 4. Missing Tests Identified

1. **Backend API coverage gaps**:
   - `devices.py` (45% covered): `POST /api/v1/devices`, `PATCH /api/v1/devices/{device_code}` (enable/disable, 409 conflict, 404).
   - `auth.py` (58% covered): `POST /api/v1/auth/logout`, `GET/POST/PATCH /api/v1/users`.
   - `alerts.py` (70% covered): `POST /api/v1/alerts/{id}/resolve`, date/status/severity filter combinations.
   - `transformer.py` (70% covered): `PUT /api/v1/transformer/config`.
   - `system.py` (71% covered): `GET /api/v1/system/settings`, `PUT /api/v1/system/settings/{key}`, `GET /api/v1/system/audit-logs`.
   - `telemetry.py`: `GET /api/v1/telemetry/export`.
2. **Simulation scenarios**: `overvoltage`, `undervoltage`, `sensor_failure`, `communication_failure`, and `multiple_abnormal` in `SimulationEngine._build_payload`.
3. **MQTT lifecycle**: `MQTTIngestor.start()`, `stop()`, `on_connect`, `on_disconnect` callbacks, and broker unavailability recovery.
4. **Frontend gaps**: `DevicesPage` registration/toggle (31.34% coverage), `SimulationBanner` button actions, `SettingsPage` save config, and `TelemetryContext` WebSocket reconnect/message handling.
5. **PostgreSQL integration**: Automated test run against PostgreSQL (currently all CI tests run against SQLite).
