# AI-Based Transformer Health Monitoring & Predictive Maintenance System (Edge AI + LoRa)

A production-grade industrial IoT monitoring platform for a **single-phase distribution transformer** (`230V AC` primary stepped down to `6V AC` secondary for sensor demonstration) using an **ESP32** microcontroller, **4 temperature sensors (`T1`–`T4`)**, **1 voltage sensor (`V1`)**, **LoRa wireless communication**, **MQTT / REST ingestion**, **WebSocket live streaming**, **explainable AI anomaly detection**, and a **React + TypeScript SCADA dashboard**.

---

## Key Features

- **10-Module Industrial SCADA Console**: Overview, Live Monitoring, Transformer Health, AI Predictions, Sensor Analytics, Alerts & Notifications, Historical Data, Reports, Device Management, and Settings.
- **Strict Hardware vs. Simulation Separation**: Every telemetry reading, health snapshot, prediction, and alert carries its `data_source` (`HARDWARE` vs `SIMULATION`), and the header displays the live mode indicator (`LIVE HARDWARE`, `SIMULATION MODE`, `DISCONNECTED`).
- **Accurate 230V / 6V Step-Down Representation**: Sensor `V1` measures and displays the actual `6V AC` secondary-side voltage (`voltage_secondary_v`), alongside a clearly labeled derived primary equivalent (`voltage_primary_est_v`) computed from configured transformer ratios.
- **Missing Sensor Integrity**: Disconnected sensors report `null` / `"Sensor offline"` / `"No data"`—never fabricated zeros.
- **Transparent Health Scoring**: Configurable weighted score (`0–100`) across Thermal (35%), Voltage (25%), Sensor Availability (15%), Communication (15%), and Trend (10%) with human-readable explanations.
- **Modular Edge/Cloud AI**: Combines deterministic `RuleBasedAnomalyEngine` with unsupervised Scikit-learn `IsolationForest` once `>= 30` baseline readings exist, explicitly reporting `"Insufficient data"` below minimum thresholds.
- **Deduplicated Alerting with Hysteresis**: Covers all 10 fault/connectivity categories with cooldown deduplication, escalation, and operator acknowledgement/resolution.
- **Dynamic PDF & CSV Reports**: Daily, weekly, monthly, and custom date-range reports generated directly from persisted database records in `Asia/Kolkata` (`IST`) time.
- **RBAC & Security**: `ADMIN`, `ENGINEER`, and `VIEWER` roles, JWT auth, `bcrypt` password hashing, `X-Device-Key` ingestion auth, sliding-window rate limiting, audit logging, and strict Pydantic validation.

---

## System Architecture

See [docs/architecture.md](docs/architecture.md), [docs/database-schema.md](docs/database-schema.md), [docs/api-documentation.md](docs/api-documentation.md), and [docs/hardware-integration.md](docs/hardware-integration.md).

### Technology Stack
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide React, React Router v6
- **Backend**: Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, WebSockets, FPDF2, Scikit-learn
- **IoT / Messaging**: Mosquitto MQTT (`paho-mqtt`) + authenticated REST fallback (`/api/v1/telemetry`)
- **Database**: PostgreSQL 16 (Docker/Production) & SQLite WAL (local dev/CI)
- **Testing**: Pytest + pytest-cov, Vitest + React Testing Library, Playwright E2E
- **Deployment**: Docker, Docker Compose, Nginx reverse proxy

---

## Quick Start (Local Development)

### Prerequisites
- Python 3.11+
- Node.js 20+ and npm 10+
- (Optional) Docker Desktop & Mosquitto MQTT broker

### 1. Environment Configuration
```bash
cp .env.example .env
# Update SECRET_KEY, DEVICE_INGESTION_API_KEY, and default passwords before production deployment
```

### 2. Backend Setup & Database Migrations
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Default seeded demo accounts (configurable in `.env`):
- **Admin**: `admin` / `Admin@Transformer2026!`
- **Engineer**: `engineer` / `Engineer@Transformer2026!`
- **Viewer**: `viewer` / `Viewer@Transformer2026!`

---

## Simulation Mode

When physical ESP32/LoRa hardware is disconnected, use the **Simulation Engine Control** bar on the Overview or Settings page (requires `ADMIN` or `ENGINEER` role):
1. Normal Transformer Operation
2. Overheating Condition
3. Overvoltage Condition
4. Undervoltage Condition
5. Temperature Sensor Failure
6. Communication Failure (LoRa)
7. Multiple Abnormal Conditions

Simulated packets flow through the exact same `TelemetryPipelineService` validation, health scoring, AI anomaly detection, alert deduplication, and WebSocket broadcast pipeline as real hardware.

---

## Testing Commands

See [docs/testing-guide.md](docs/testing-guide.md) for full details.

```powershell
# Backend Unit, Integration, Hardware MQTT, Performance, and Security Tests
cd backend
.\.venv\Scripts\pytest.exe -v --cov=app --cov-report=term-missing

# Frontend Unit & Component Tests
cd frontend
npm run test:coverage

# End-to-End Playwright Tests (with backend on :8000 and frontend on :5173)
cd frontend
npx playwright test
```

---

## Docker Deployment (Production Stack)

```bash
cp .env.example .env
# Set strong secrets in .env
docker compose up --build -d
```

Services started:
- `postgres` (PostgreSQL 16 with persistent volume & healthcheck)
- `mosquitto` (Eclipse Mosquitto MQTT broker on port `1883`)
- `backend` (Runs `alembic upgrade head` then `uvicorn app.main:app` on port `8000`)
- `frontend` (Nginx serving built React bundle + proxying `/api/` and `/ws/` on port `80`)
