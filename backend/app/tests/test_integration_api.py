from datetime import datetime, timezone

from app.core.config import get_settings
from app.simulation.engine import simulation_engine


def test_full_telemetry_ingestion_and_retrieval(client, admin_headers):
    settings = get_settings()
    now_iso = datetime.now(timezone.utc).isoformat()
    resp = client.post(
        "/api/v1/telemetry",
        headers={"X-Device-Key": settings.DEVICE_INGESTION_API_KEY},
        json={
            "transformer_id": "TR-001",
            "device_id": "ESP32-001",
            "message_id": "int-msg-001",
            "timestamp": now_iso,
            "voltage": 6.12,
            "temperatures": {"T1": 34.5, "T2": 36.2, "T3": 35.1, "T4": 30.8},
            "communication": {"protocol": "LoRa", "rssi": -72.0, "snr": 9.2},
        },
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["status"] == "accepted"
    assert body["data_source"] == "HARDWARE"
    assert body["health_score"] >= 90.0

    # Latest reading
    latest = client.get("/api/v1/telemetry/latest", headers=admin_headers)
    assert latest.status_code == 200
    ldata = latest.json()
    assert ldata["voltage_secondary_v"] == 6.12
    # Verify 6V secondary is not mislabeled as 230V and primary est is computed separately
    assert ldata["voltage_primary_est_v"] > 200.0

    # History retrieval
    hist = client.get("/api/v1/telemetry/history?window=1h", headers=admin_headers)
    assert hist.status_code == 200
    assert hist.json()["total"] == 1

    # Health, Predictions, Devices
    health = client.get("/api/v1/transformer/health", headers=admin_headers)
    assert health.status_code == 200
    assert health.json()["current_health"]["condition"] == "NORMAL"

    preds = client.get("/api/v1/predictions", headers=admin_headers)
    assert preds.status_code == 200
    assert preds.json()["latest"]["risk_level"] == "Low"

    devs = client.get("/api/v1/devices", headers=admin_headers)
    assert devs.status_code == 200
    assert devs.json()["devices"][0]["status"] == "ONLINE"
    assert devs.json()["remote_ota_supported"] is False


def test_alert_creation_acknowledgement_and_reports(client, engineer_headers, admin_headers):
    settings = get_settings()
    resp = client.post(
        "/api/v1/telemetry",
        headers={"X-Device-Key": settings.DEVICE_INGESTION_API_KEY},
        json={
            "transformer_id": "TR-001",
            "device_id": "ESP32-001",
            "message_id": "int-alert-001",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "voltage": 7.25,
            "temperatures": {"T1": 74.0, "T2": 45.0, "T3": 44.0, "T4": 33.0},
            "communication": {"protocol": "LoRa", "rssi": -78.0, "snr": 6.5},
        },
    )
    assert resp.status_code == 201
    assert resp.json()["alerts_triggered"] >= 2

    alerts = client.get("/api/v1/alerts", headers=engineer_headers).json()
    assert alerts["active_count"] >= 2
    alert_id = alerts["items"][0]["id"]

    ack = client.post(f"/api/v1/alerts/{alert_id}/acknowledge", headers=engineer_headers)
    assert ack.status_code == 200
    assert ack.json()["alert"]["status"] == "ACKNOWLEDGED"

    # Report preview & PDF/CSV download
    preview = client.get("/api/v1/reports/preview?period=daily", headers=engineer_headers)
    assert preview.status_code == 200
    assert preview.json()["total_readings"] == 1

    pdf_res = client.get("/api/v1/reports/download?period=daily&format=pdf", headers=engineer_headers)
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF")

    csv_res = client.get("/api/v1/reports/download?period=daily&format=csv", headers=engineer_headers)
    assert csv_res.status_code == 200
    assert b"Secondary Voltage" in csv_res.content

    # System status
    sys_res = client.get("/api/v1/system/status", headers=admin_headers)
    assert sys_res.status_code == 200
    assert sys_res.json()["database_connected"] is True


def test_simulation_lifecycle_and_websocket(client, engineer_headers):
    token = engineer_headers["Authorization"].split(" ")[1]
    with client.websocket_connect(f"/ws/telemetry?token={token}") as ws:
        ws.send_text("ping")
        assert ws.receive_text() == "pong"

        start = client.post(
            "/api/v1/simulation/start",
            headers=engineer_headers,
            json={"scenario": "overheating", "speed": 2.0, "transformer_code": "TR-001"},
        )
        assert start.status_code == 200
        assert start.json()["running"] is True
        assert start.json()["mode"] == "SIMULATION MODE"

        # Step deterministically in test DB
        simulation_engine.step_once()
        stop = client.post("/api/v1/simulation/stop", headers=engineer_headers)
        assert stop.status_code == 200
        assert stop.json()["running"] is False

        reset = client.post("/api/v1/simulation/reset", headers=engineer_headers)
        assert reset.status_code == 200
        assert reset.json()["tick_count"] == 0
