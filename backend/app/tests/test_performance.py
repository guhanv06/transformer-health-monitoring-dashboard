import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from app.core.config import get_settings


def test_ingestion_throughput_and_historical_query_performance(client, admin_headers):
    settings = get_settings()
    base_ts = datetime.now(timezone.utc) - timedelta(minutes=10)

    # Measure batch ingestion of 60 readings
    t0 = time.perf_counter()
    for i in range(60):
        resp = client.post(
            "/api/v1/telemetry",
            headers={"X-Device-Key": settings.DEVICE_INGESTION_API_KEY},
            json={
                "transformer_id": "TR-001",
                "device_id": "ESP32-001",
                "message_id": f"perf-msg-{i}",
                "timestamp": (base_ts + timedelta(seconds=i * 5)).isoformat(),
                "voltage": 6.0 + (i % 5) * 0.02,
                "temperatures": {
                    "T1": 35.0 + i * 0.05,
                    "T2": 36.0 + i * 0.05,
                    "T3": 35.5 + i * 0.05,
                    "T4": 31.0,
                },
                "communication": {"protocol": "LoRa", "rssi": -76.0, "snr": 8.0},
            },
        )
        assert resp.status_code == 201
    ingest_elapsed = time.perf_counter() - t0
    assert ingest_elapsed < 15.0, f"60 telemetry ingestions took too long: {ingest_elapsed:.2f}s"

    # Measure historical query performance
    q0 = time.perf_counter()
    hist = client.get("/api/v1/telemetry/history?window=1h&page_size=100", headers=admin_headers)
    q_elapsed = time.perf_counter() - q0
    assert hist.status_code == 200
    assert hist.json()["total"] == 60
    assert q_elapsed < 1.0, f"Historical query exceeded 1s target: {q_elapsed:.3f}s"

    # Measure concurrent read requests
    def fetch_health(_):
        return client.get("/api/v1/transformer/health", headers=admin_headers).status_code

    c0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=8) as pool:
        codes = list(pool.map(fetch_health, range(16)))
    c_elapsed = time.perf_counter() - c0
    assert all(code == 200 for code in codes)
    assert c_elapsed < 5.0
