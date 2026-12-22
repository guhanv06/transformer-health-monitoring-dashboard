# Testing Guide

## 1. Backend Tests (Unit, Integration, Hardware MQTT, Performance, Security)

```powershell
cd backend
.\.venv\Scripts\pytest.exe -v --cov=app --cov-report=term-missing
```

Covers:
- `test_unit_core.py`: Validation, health scoring, rule-based + IsolationForest anomaly detection, alert deduplication/hysteresis, heartbeat timeouts.
- `test_integration_api.py`: End-to-end REST API, RBAC, WebSocket stream, simulation lifecycle, PDF/CSV reports.
- `test_hardware_mqtt.py`: Mocked MQTT packet ingestion, duplicate packets, malformed payloads, missing sensors, out-of-order messages.
- `test_performance.py`: 60-packet ingestion throughput, historical query latency (<1s), concurrent API reads.
- `test_security.py`: 401/403 enforcement, SQL injection, XSS payload rejection, sliding-window 429 rate limiting.

## 2. Frontend Unit & Component Tests (Vitest + React Testing Library)

```powershell
cd frontend
npm run test:coverage
```

## 3. End-to-End Tests (Playwright)

Ensure backend (port 8000) and frontend (port 5173) are running, then run:

```powershell
cd frontend
npx playwright test
```

## 4. Benchmark Environment Note
Local benchmark tests execute on Windows 11 with Python 3.11.4, SQLite (WAL mode) for CI/dev, and Node v24.19.0.
