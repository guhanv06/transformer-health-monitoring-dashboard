# Controlled Development Phase Roadmap

## Phase 1: Codebase Audit & Project Foundation *(Current — Complete)*
- Full inspection of backend, frontend, database, MQTT/LoRa ingestion, WebSocket pipeline, AI anomaly detection, security, and tests.
- Verified local backend (`pytest`: 23/23 passing, 87% coverage), frontend (`vitest`: 11/11 passing, 83.26% coverage; `vite build` passing), and REST/MQTT -> DB -> WebSocket data flow.
- Documented bugs, hardware-isolation gaps, security weaknesses, and deployment blockers without altering core architecture.

---

## Phase 2: Hardware Isolation, Production Security & Config Hardening *(Next — Awaiting Approval)*
1. **Strict Hardware-Only Production Mode**:
   - Add `SIMULATION_ENABLED` env flag (default `false` when `APP_ENV=production`) gating `/api/v1/simulation/*` and hiding simulation UI controls when disabled.
   - Separate simulation runtime state from physical `Device` / `Sensor` DB status rows so simulation never mutates `ESP32-001` hardware `packet_count`, `status`, or `max_recorded_value`.
   - Fix `SimulationEngine.status()` mode inference so `"LIVE HARDWARE"` requires a fresh non-timed-out `HARDWARE` heartbeat.
2. **Production Secrets & Security Hardening**:
   - Fail fast on startup if `APP_ENV=production` uses default `SECRET_KEY`, `DEVICE_INGESTION_API_KEY`, or default seeded passwords.
   - Make default demo user seeding opt-in (`SEED_DEMO_USERS=false` in production).
   - Add per-device API key support (`api_key_hash` or dedicated device tokens), require auth on `/api/v1/system/status`, enforce `RATE_LIMIT_REQUESTS_PER_MINUTE` globally with proxy-aware IP extraction, and move WebSocket auth off URL query params (e.g. `Sec-WebSocket-Protocol` or short-lived WS ticket).

---

## Phase 3: Real ESP32 / LoRa & Cloud MQTT Integration
1. Add TLS/SSL (`MQTT_TLS_ENABLED`, CA cert support) to `MQTTIngestor` in `mqtt_client.py` for secure port `8883` cloud brokers (HiveMQ Cloud / EMQX Cloud).
2. Harden `infrastructure/mqtt/mosquitto.conf` (`allow_anonymous false`, password file, TLS listener).
3. Support optional gateway-assigned UTC timestamps and explicit invalid-reading persistence (`is_valid=False` + `validation_errors_json`) when ESP32 probes report sensor error codes (e.g. `-127°C` DS18B20 disconnect).
4. Add end-to-end hardware-gateway integration tests and broker reconnect tests.

---

## Phase 4: Real-Time Frontend Optimization, Multi-Asset & Incomplete Features
1. Update `TelemetryContext.tsx` to incrementally merge WebSocket `telemetry_update` frames into React state instead of firing 8 REST requests per telemetry tick.
2. Support dynamic transformer selection (`TR-001`, `TR-002`, ...) across all frontend pages instead of hardcoded `"TR-001"`.
3. Implement `maintenance_records` CRUD API and UI integration, plus scheduled telemetry retention cleanup (`TELEMETRY_RETENTION_DAYS`).
4. Expand test coverage across `devices.py`, `auth.py`, `alerts.py`, `DevicesPage`, `SettingsPage`, and `TelemetryContext`.

---

## Phase 5: Production Deployment Configuration & Verification
1. Populate `frontend/vercel.json` (SPA rewrites), `backend/Procfile`, and `render.yaml` (single-worker Uvicorn + PostgreSQL + managed MQTT env configuration).
2. Verify production builds, PostgreSQL migrations (`alembic upgrade head`), TLS MQTT ingestion from physical ESP32/LoRa gateway, and live Vercel <-> backend WebSocket connectivity.
