# Known Issues, Bugs & Technical Debt (Phase 1 Audit)

Severity scale: **High** (blocks production accuracy, security, or deployment) | **Medium** (reliability, performance, or missing feature) | **Low** (test coverage or cleanup).

---

## High Severity

1. **Simulation Mutates Shared Physical Device & Sensor State**
   - **Location**: [telemetry_pipeline.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/services/telemetry_pipeline.py#L160-L199), [engine.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/simulation/engine.py#L243-L272)
   - **Details**: `TelemetryPipelineService.process_telemetry` updates `Device` (`ESP32-001`) and `Sensor` (`T1..T4, V1`) rows (`status`, `last_heartbeat_at`, `packet_count`, `last_reading_value`, `max_recorded_value`) even when `data_source == "SIMULATION"`. Stopping simulation after any prior `HARDWARE` reading can also cause `SimulationEngine.status()` to report `"LIVE HARDWARE"` using stale hardware data + simulation's `"ONLINE"` device flag.
2. **Simulation Not Disabled by Default in Production**
   - **Location**: [config.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/core/config.py), [simulation.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/api/simulation.py), [SimulationBanner.tsx](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/frontend/src/components/SimulationBanner.tsx)
   - **Details**: There is no `SIMULATION_ENABLED` flag; simulation endpoints and UI controls remain active even when `APP_ENV=production`.
3. **Hardcoded Default Secrets & Demo Users Seeded Unconditionally**
   - **Location**: [config.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/core/config.py#L19-L54), [seed_service.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/services/seed_service.py#L17-L49)
   - **Details**: `SECRET_KEY`, `DEVICE_INGESTION_API_KEY`, and `DEFAULT_*_PASSWORD` fallback to well-known strings without failing startup in `APP_ENV=production`.
4. **Empty Deployment Configuration Files & Vercel Backend Incompatibility**
   - **Location**: [backend/Procfile](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/Procfile), [frontend/vercel.json](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/frontend/vercel.json), [render.yaml](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/render.yaml)
   - **Details**: All three files are 0 bytes. `frontend/vercel.json` lacks SPA fallback rewrites (`/(.*) -> /index.html`). The FastAPI backend requires an always-on single-worker host (cannot run on Vercel Serverless Functions due to WebSockets, persistent `paho-mqtt` thread, `_heartbeat_loop()`, and `SimulationEngine` thread).
5. **No MQTT TLS/SSL Support & Anonymous Local Broker Config**
   - **Location**: [mqtt_client.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/mqtt/mqtt_client.py#L70-L112), [mosquitto.conf](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/infrastructure/mqtt/mosquitto.conf)
   - **Details**: `MQTTIngestor.start()` does not configure `tls_set()` for port `8883` cloud brokers, and `mosquitto.conf` sets `allow_anonymous true`.

---

## Medium Severity

6. **WebSocket JWT Exposed in Query String**
   - **Location**: [main.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/main.py#L115), [api.ts](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/frontend/src/services/api.ts#L85-L92)
   - **Details**: `/ws/telemetry?token=<jwt>` logs the bearer JWT in HTTP server and proxy access logs.
7. **Frontend `TelemetryContext` Re-Fetches All 8 Endpoints Per WebSocket Tick**
   - **Location**: [TelemetryContext.tsx](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/frontend/src/context/TelemetryContext.tsx#L120-L127)
   - **Details**: Receiving a `telemetry_update` frame triggers `refreshAll()` (8 parallel REST calls) instead of applying incremental state updates from the WebSocket payload.
8. **Rate Limiter Incomplete & Not Proxy-Aware**
   - **Location**: [rate_limit.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/core/rate_limit.py#L37-L46)
   - **Details**: General `RATE_LIMIT_REQUESTS_PER_MINUTE` is not enforced on general API routes, and `request.client.host` does not account for reverse-proxy headers (`X-Forwarded-For`).
9. **Unauthenticated System Status Endpoint**
   - **Location**: [system.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/api/system.py#L26-L54)
   - **Details**: `GET /api/v1/system/status` exposes MQTT broker host/port/topic and device counts without authentication.
10. **Unused `maintenance_records` Table & Unimplemented Data Retention Job**
    - **Location**: [system.py (models)](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/models/system.py#L9-L23), [config.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/core/config.py#L44)
    - **Details**: `maintenance_records` has no API routes or UI; `TELEMETRY_RETENTION_DAYS` (`90`) has no automated purge/archival job.
11. **Hardcoded `"TR-001"` in Frontend & Strict Timestamp Requirement on ESP32 Payloads**
    - **Location**: [TelemetryContext.tsx](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/frontend/src/context/TelemetryContext.tsx#L63-L73), [telemetry.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/schemas/telemetry.py#L36)
    - **Details**: Frontend hardcodes `TR-001` across pages; ESP32/LoRa payloads without an explicit `timestamp` fail validation instead of allowing gateway/server timestamp fallback when configured.
12. **Synchronous `IsolationForest.fit()` Inside Ingestion Request Path**
    - **Location**: [anomaly_engine.py](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/backend/app/ai/anomaly_engine.py#L315-L326)
    - **Details**: Re-fits a 60-tree `IsolationForest` on every reading once `>= 30` readings exist, adding per-packet latency under load.

---

## Low Severity & Fixed Minimal Blocker

13. **Frontend Test-File TypeScript Build Error *(Minimally Fixed in Phase 1 to Verify Build)***
    - **Location**: [setup.ts](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/frontend/src/tests/setup.ts), [dashboard.test.tsx](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/frontend/src/tests/dashboard.test.tsx), [pages.test.tsx](file:///D:/GUHAN/projects/transformer-health-monitoring-dashboard/frontend/src/tests/pages.test.tsx)
    - **Details**: `tsc -b` failed on `global` (missing `@types/node`) and inferred `"ADMIN"` literal on `setupMockApi`. Replaced `global` with `globalThis` and typed `userObj: User` so `npm run build` (`tsc -b && vite build`) passes cleanly.
14. **Untested API Endpoints & Scenarios**:
    - Missing backend tests for `/users`, `/system/settings`, `/system/audit-logs`, `/devices` POST/PATCH, `/transformer/config`, `/alerts/{id}/resolve`, `/telemetry/export`, and 5 simulation scenarios; missing frontend tests for `DevicesPage` actions and `TelemetryContext` WebSocket lifecycle; no PostgreSQL CI test run yet.
