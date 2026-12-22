import json
from datetime import datetime, timedelta, timezone

from app.models.device import Device
from app.models.telemetry import TelemetryReading
from app.mqtt.mqtt_client import MQTTIngestor


def test_mqtt_ingestor_processes_valid_and_duplicate_packets(db_session):
    ingestor = MQTTIngestor()
    ts = datetime.now(timezone.utc).isoformat()
    payload = {
        "device_id": "ESP32-001",
        "message_id": "lora-pkt-101",
        "timestamp": ts,
        "voltage": 6.08,
        "temperatures": {"T1": 33.5, "T2": 34.2, "T3": 33.8, "T4": 30.9},
        "communication": {"protocol": "LoRa", "rssi": -79.0, "snr": 7.8},
    }

    res1 = ingestor.process_raw_message(
        "transformer/TR-001/telemetry",
        json.dumps(payload).encode("utf-8"),
        db=db_session,
    )
    assert res1["status"] == "accepted"
    assert res1["duplicate"] is False

    # Duplicate message_id ignored cleanly
    res2 = ingestor.process_raw_message(
        "transformer/TR-001/telemetry",
        json.dumps(payload).encode("utf-8"),
        db=db_session,
    )
    assert res2["status"] == "duplicate_ignored"
    assert res2["duplicate"] is True


def test_mqtt_ingestor_rejects_malformed_and_invalid_lora_packets(db_session):
    ingestor = MQTTIngestor()

    bad_json = ingestor.process_raw_message("transformer/TR-001/telemetry", b"{not-json", db=db_session)
    assert bad_json["status"] == "rejected"

    bad_lora = {
        "device_id": "ESP32-001",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "voltage": 99.0,  # Invalid for 6V secondary sensor
        "temperatures": {"T1": 33.5, "T2": 34.2, "T3": 33.8, "T4": 30.9},
        "communication": {"protocol": "LoRa", "rssi": -75.0, "snr": 8.0},
    }
    res = ingestor.process_raw_message(
        "transformer/TR-001/telemetry",
        json.dumps(bad_lora).encode("utf-8"),
        db=db_session,
    )
    assert res["status"] == "rejected"


def test_mqtt_missing_sensor_and_out_of_order_recovery(db_session):
    ingestor = MQTTIngestor()
    now = datetime.now(timezone.utc)

    # Packet with T3 missing
    p1 = {
        "device_id": "ESP32-001",
        "message_id": "lora-missing-t3",
        "timestamp": now.isoformat(),
        "voltage": 6.02,
        "temperatures": {"T1": 35.0, "T2": 36.0, "T3": None, "T4": 31.0},
        "communication": {"protocol": "LoRa", "rssi": -82.0, "snr": 6.0},
    }
    r1 = ingestor.process_raw_message("transformer/TR-001/telemetry", json.dumps(p1).encode(), db=db_session)
    assert r1["status"] == "accepted"

    # Out-of-order older packet still accepted without crashing
    p_older = {
        "device_id": "ESP32-001",
        "message_id": "lora-older-1",
        "timestamp": (now - timedelta(seconds=20)).isoformat(),
        "voltage": 6.01,
        "temperatures": {"T1": 34.5, "T2": 35.5, "T3": 34.8, "T4": 30.9},
        "communication": {"protocol": "LoRa", "rssi": -80.0, "snr": 7.0},
    }
    r2 = ingestor.process_raw_message("transformer/TR-001/telemetry", json.dumps(p_older).encode(), db=db_session)
    assert r2["status"] == "accepted"

    # Latest reading ordered by timestamp_utc should still be p1 (with T3=None)
    latest = (
        db_session.query(TelemetryReading)
        .order_by(TelemetryReading.timestamp_utc.desc())
        .first()
    )
    assert latest.message_id == "lora-missing-t3"
    assert latest.t3_c is None

    dev = db_session.query(Device).filter(Device.device_code == "ESP32-001").first()
    assert dev.status == "ONLINE"
