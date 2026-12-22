from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.ai.anomaly_engine import HybridScikitLearnEngine, RuleBasedAnomalyEngine
from app.models.device import Device
from app.models.telemetry import TelemetryReading
from app.models.transformer import Transformer
from app.schemas.telemetry import CommunicationPayload, TelemetryIngestRequest, TemperaturesPayload
from app.services.alert_service import AlertService
from app.services.connectivity_monitor import check_device_heartbeats
from app.services.health_service import HealthScoringService
from app.services.telemetry_pipeline import TelemetryPipelineService


def _make_reading(
    v=6.0,
    t1=35.0,
    t2=36.0,
    t3=35.5,
    t4=31.0,
    rssi=-75.0,
    snr=8.5,
    offset_sec=0,
):
    ts = datetime.now(timezone.utc) - timedelta(seconds=offset_sec)
    temps = [x for x in (t1, t2, t3, t4) if x is not None]
    return TelemetryReading(
        transformer_id=1,
        device_id=1,
        timestamp_utc=ts,
        received_at_utc=ts,
        data_source="HARDWARE",
        voltage_secondary_v=v,
        voltage_primary_est_v=round(v * (230.0 / 6.0), 2) if v is not None else None,
        t1_c=t1,
        t2_c=t2,
        t3_c=t3,
        t4_c=t4,
        avg_temp_c=round(sum(temps) / len(temps), 2) if temps else None,
        max_temp_c=max(temps) if temps else None,
        max_temp_sensor="T2" if temps else None,
        comm_protocol="LoRa",
        rssi=rssi,
        snr=snr,
        is_valid=True,
    )


def test_telemetry_validation_valid_and_missing_sensors():
    payload = TelemetryIngestRequest(
        transformer_id="TR-001",
        device_id="ESP32-001",
        timestamp="2026-12-22T10:30:00Z",
        voltage=6.05,
        temperatures=TemperaturesPayload(T1=34.0, T2=35.2, T3=None, T4=31.0),
        communication=CommunicationPayload(protocol="LoRa", rssi=-78.0, snr=7.5),
    )
    assert payload.voltage == 6.05
    assert payload.temperatures.T3 is None


@pytest.mark.parametrize("bad_voltage", [-1.0, 26.0, float("nan"), float("inf")])
def test_telemetry_validation_rejects_invalid_voltage(bad_voltage):
    with pytest.raises(ValidationError):
        TelemetryIngestRequest(
            transformer_id="TR-001",
            device_id="ESP32-001",
            timestamp="2026-12-22T10:30:00Z",
            voltage=bad_voltage,
            temperatures=TemperaturesPayload(T1=34.0, T2=35.0, T3=34.0, T4=31.0),
        )


@pytest.mark.parametrize("bad_temp", [-50.0, 250.0, float("nan")])
def test_telemetry_validation_rejects_invalid_temperature(bad_temp):
    with pytest.raises(ValidationError):
        TemperaturesPayload(T1=bad_temp, T2=35.0, T3=34.0, T4=31.0)


def test_health_score_optimal_warning_critical_and_offline(db_session):
    tr = db_session.query(Transformer).filter(Transformer.transformer_code == "TR-001").first()
    dev = db_session.query(Device).filter(Device.device_code == "ESP32-001").first()
    dev.status = "ONLINE"

    # Normal reading
    normal_r = _make_reading(v=6.0, t1=35.0, t2=36.0, t3=35.5, t4=31.0)
    res_ok = HealthScoringService.evaluate(tr, normal_r, [normal_r], dev)
    assert res_ok.overall_score >= 90.0
    assert res_ok.category == "Excellent"
    assert res_ok.condition == "NORMAL"

    # Warning temperature reading
    warn_r = _make_reading(v=6.0, t1=42.0, t2=59.0, t3=45.0, t4=35.0)
    res_warn = HealthScoringService.evaluate(tr, warn_r, [normal_r, warn_r], dev)
    assert res_warn.condition == "WARNING"
    assert "T2" in res_warn.explanation

    # Critical temperature + overvoltage
    crit_r = _make_reading(v=7.3, t1=62.0, t2=76.0, t3=65.0, t4=40.0)
    res_crit = HealthScoringService.evaluate(tr, crit_r, [normal_r, crit_r], dev)
    assert res_crit.condition == "CRITICAL"
    assert res_crit.overall_score < 50.0

    # All sensors offline
    offline_r = _make_reading(v=None, t1=None, t2=None, t3=None, t4=None)
    res_off = HealthScoringService.evaluate(tr, offline_r, [], dev)
    assert res_off.condition == "OFFLINE"
    assert res_off.overall_score == 0.0


def test_rule_based_and_hybrid_ml_anomaly_detection(db_session):
    tr = db_session.query(Transformer).filter(Transformer.transformer_code == "TR-001").first()
    dev = db_session.query(Device).filter(Device.device_code == "ESP32-001").first()
    rule_engine = RuleBasedAnomalyEngine()

    # Insufficient data (< 5 samples)
    r1 = _make_reading(v=6.0, t1=35.0, t2=36.0, t3=35.0, t4=31.0)
    pred_small = rule_engine.analyze(tr, r1, [], dev)
    assert pred_small.data_sufficiency == "INSUFFICIENT_DATA"
    assert pred_small.risk_level == "Low"

    # Temperature sudden spike + voltage excursion -> High/Critical
    hist = [_make_reading(v=6.0, t1=35.0, t2=36.0 + i * 2.0, t3=35.0, t4=31.0, offset_sec=(5 - i) * 5) for i in range(5)]
    hot = _make_reading(v=7.15, t1=52.0, t2=72.0, t3=54.0, t4=34.0)
    pred_hot = rule_engine.analyze(tr, hot, hist, dev)
    assert pred_hot.data_sufficiency == "SUFFICIENT"
    assert pred_hot.risk_level in ("High", "Critical")
    assert "T2" in pred_hot.contributing_sensors
    assert "V1" in pred_hot.contributing_sensors

    # Hybrid Scikit-Learn IsolationForest activates with >= 30 baseline samples
    baseline = [_make_reading(v=6.0 + (i % 3) * 0.02, t1=35.0, t2=36.0, t3=35.5, t4=31.0, offset_sec=40 - i) for i in range(32)]
    hybrid = HybridScikitLearnEngine()
    pred_ml = hybrid.analyze(tr, hot, baseline, dev)
    assert pred_ml.is_ml_model_used is True
    assert pred_ml.inference_engine == "HYBRID_RULE_AND_SKLEARN_IF"


def test_alert_generation_deduplication_and_hysteresis(db_session):
    tr = db_session.query(Transformer).filter(Transformer.transformer_code == "TR-001").first()
    dev = db_session.query(Device).filter(Device.device_code == "ESP32-001").first()
    now = datetime.now(timezone.utc)

    # First high temp triggers alert
    p1 = TelemetryIngestRequest(
        transformer_id="TR-001",
        device_id="ESP32-001",
        message_id="dedup-1",
        timestamp=now - timedelta(seconds=10),
        voltage=6.0,
        temperatures=TemperaturesPayload(T1=58.0, T2=36.0, T3=35.0, T4=31.0),
    )
    res1 = TelemetryPipelineService.process_telemetry(db_session, p1, data_source="HARDWARE", broadcast=False)
    assert res1.alerts_triggered >= 1

    # Second identical condition increments occurrence_count instead of duplicating alert
    p2 = TelemetryIngestRequest(
        transformer_id="TR-001",
        device_id="ESP32-001",
        message_id="dedup-2",
        timestamp=now - timedelta(seconds=5),
        voltage=6.0,
        temperatures=TemperaturesPayload(T1=59.0, T2=36.0, T3=35.0, T4=31.0),
    )
    res2 = TelemetryPipelineService.process_telemetry(db_session, p2, data_source="HARDWARE", broadcast=False)
    assert res2.alerts_triggered == 0

    # Recovery below hysteresis (55 - 2 = 53°C) resolves alert
    p3 = TelemetryIngestRequest(
        transformer_id="TR-001",
        device_id="ESP32-001",
        message_id="dedup-3",
        timestamp=now,
        voltage=6.0,
        temperatures=TemperaturesPayload(T1=48.0, T2=36.0, T3=35.0, T4=31.0),
    )
    TelemetryPipelineService.process_telemetry(db_session, p3, data_source="HARDWARE", broadcast=False)
    from app.models.alert import Alert
    active_t1 = db_session.query(Alert).filter(Alert.sensor_code == "T1", Alert.status == "ACTIVE").all()
    assert len(active_t1) == 0


def test_device_heartbeat_timeout_marks_offline(db_session):
    dev = db_session.query(Device).filter(Device.device_code == "ESP32-001").first()
    dev.status = "ONLINE"
    dev.last_heartbeat_at = datetime.now(timezone.utc) - timedelta(seconds=120)
    db_session.commit()

    timed_out = check_device_heartbeats(db_session)
    assert "ESP32-001" in timed_out
    db_session.refresh(dev)
    assert dev.status == "OFFLINE"
