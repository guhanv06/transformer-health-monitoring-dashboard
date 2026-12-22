# API Documentation

Base URL: `/api/v1` (interactive OpenAPI docs available at `/docs`).

## Authentication
- `POST /api/v1/auth/login` — Returns JWT bearer token and user profile (`ADMIN`, `ENGINEER`, `VIEWER`).
- `POST /api/v1/auth/logout` — Records audit logout event.
- `GET /api/v1/auth/me` — Returns current authenticated user.
- `GET /api/v1/users`, `POST /api/v1/users`, `PATCH /api/v1/users/{id}` — Admin user management.

## Telemetry
- `POST /api/v1/telemetry` — Hardware telemetry ingestion (`X-Device-Key` header or `ADMIN`/`ENGINEER` JWT).
- `GET /api/v1/telemetry/latest?transformer_code=TR-001&data_source=ALL` — Latest reading.
- `GET /api/v1/telemetry/history?window=1h&page=1&page_size=100` — Paginated history (`15m`, `1h`, `6h`, `24h`, `7d`, or custom `start`/`end`) + aggregate min/max/avg summary.
- `GET /api/v1/telemetry/export` — Download CSV of telemetry records.

## Transformer Health & Config
- `GET /api/v1/transformer/health` — Current health snapshot, sub-scores, explanation, and history.
- `PUT /api/v1/transformer/config` — (`ADMIN`) Update nominal primary/secondary voltages and warning/critical thresholds.

## Alerts
- `GET /api/v1/alerts` — Filter by `severity`, `status`, `data_source`, `start`, `end`.
- `POST /api/v1/alerts/{alert_id}/acknowledge` — (`ADMIN`, `ENGINEER`) Acknowledge alert.
- `POST /api/v1/alerts/{alert_id}/resolve` — (`ADMIN`, `ENGINEER`) Resolve alert.

## AI Predictions
- `GET /api/v1/predictions` — Latest prediction, model disclaimer, and prediction history.

## Devices & Sensors
- `GET /api/v1/devices` — ESP32 nodes, LoRa RF metrics, and calibrated sensor inventory.
- `POST /api/v1/devices` — (`ADMIN`) Register new device.
- `PATCH /api/v1/devices/{device_code}` — (`ADMIN`) Update metadata or enable/disable device.

## Simulation & Reports & System
- `GET /api/v1/simulation/status`, `POST /api/v1/simulation/start`, `POST /api/v1/simulation/stop`, `POST /api/v1/simulation/reset`
- `GET /api/v1/reports/preview`, `GET /api/v1/reports/download?format=pdf|csv&period=daily|weekly|monthly|custom`
- `GET /api/v1/system/status` — Database, MQTT, WebSocket, and mode health probe.
- `WS /ws/telemetry?token=<jwt>` — Real-time telemetry & alert push stream.
