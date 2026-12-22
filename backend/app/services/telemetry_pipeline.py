import json
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.ai.anomaly_engine import HybridScikitLearnEngine
from app.core.logging import get_logger
from app.models.device import Device, Sensor
from app.models.health import TransformerHealthHistory
from app.models.prediction import Prediction
from app.models.telemetry import TelemetryReading
from app.models.transformer import Transformer
from app.repositories.telemetry_repo import TelemetryRepository
from app.schemas.telemetry import TelemetryIngestRequest, TelemetryIngestResponse
from app.services.alert_service import AlertService
from app.services.health_service import HealthScoringService
from app.services.websocket_manager import ws_manager

logger = get_logger(__name__)
_inference_engine = HybridScikitLearnEngine()


class TelemetryPipelineService:
    """Unified ingestion, validation, health scoring, AI inference, alert, and WS broadcast pipeline."""

    @staticmethod
    def _apply_calibration(
        raw_val: Optional[float], sensor: Optional[Sensor]
    ) -> Optional[float]:
        if raw_val is None:
            return None
        if sensor is None:
            return raw_val
        return round(raw_val * sensor.calibration_scale + sensor.calibration_offset, 3)

    @classmethod
    def process_telemetry(
        cls,
        db: Session,
        payload: TelemetryIngestRequest,
        data_source: str = "HARDWARE",
        broadcast: bool = True,
    ) -> TelemetryIngestResponse:
        now = datetime.now(timezone.utc)

        # Reject timestamps noticeably in the future (> 5 minutes skew)
        if payload.timestamp > now + timedelta(minutes=5):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Telemetry timestamp cannot be more than 5 minutes in the future",
            )

        transformer = (
            db.query(Transformer)
            .filter(Transformer.transformer_code == payload.transformer_id)
            .first()
        )
        if not transformer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Unknown transformer_id '{payload.transformer_id}'",
            )

        device = (
            db.query(Device)
            .filter(
                Device.device_code == payload.device_id,
                Device.transformer_id == transformer.id,
            )
            .first()
        )
        if not device:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Unknown device_id '{payload.device_id}' for transformer '{payload.transformer_id}'",
            )
        if not device.is_enabled:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Device '{payload.device_id}' is disabled",
            )

        # Duplicate packet detection
        if payload.message_id:
            dup = TelemetryRepository.get_by_message_id(db, payload.message_id)
            if dup:
                return TelemetryIngestResponse(
                    status="duplicate_ignored",
                    duplicate=True,
                    reading_id=dup.id,
                    data_source=dup.data_source,
                )

        dup_ts = TelemetryRepository.get_by_device_and_timestamp(
            db, device.id, payload.timestamp, data_source
        )
        if dup_ts:
            return TelemetryIngestResponse(
                status="duplicate_ignored",
                duplicate=True,
                reading_id=dup_ts.id,
                data_source=dup_ts.data_source,
            )

        sensors = {
            s.sensor_code: s
            for s in db.query(Sensor)
            .filter(Sensor.transformer_id == transformer.id)
            .all()
        }

        v_sec = cls._apply_calibration(payload.voltage, sensors.get("V1"))
        v_pri_est: Optional[float] = None
        if v_sec is not None and transformer.nominal_secondary_voltage > 0:
            ratio = transformer.nominal_primary_voltage / transformer.nominal_secondary_voltage
            v_pri_est = round(v_sec * ratio, 2)

        t1 = cls._apply_calibration(payload.temperatures.T1, sensors.get("T1"))
        t2 = cls._apply_calibration(payload.temperatures.T2, sensors.get("T2"))
        t3 = cls._apply_calibration(payload.temperatures.T3, sensors.get("T3"))
        t4 = cls._apply_calibration(payload.temperatures.T4, sensors.get("T4"))

        valid_temps = {
            code: val
            for code, val in [("T1", t1), ("T2", t2), ("T3", t3), ("T4", t4)]
            if val is not None
        }
        avg_temp = round(sum(valid_temps.values()) / len(valid_temps), 2) if valid_temps else None
        max_temp_sensor = (
            max(valid_temps, key=lambda k: valid_temps[k]) if valid_temps else None
        )
        max_temp = round(valid_temps[max_temp_sensor], 2) if max_temp_sensor else None

        # Fetch recent readings of same source so hardware and simulation baselines never mix
        recent_readings = TelemetryRepository.get_recent(
            db, transformer.id, limit=120, data_source=data_source
        )

        reading = TelemetryReading(
            transformer_id=transformer.id,
            device_id=device.id,
            message_id=payload.message_id,
            timestamp_utc=payload.timestamp,
            received_at_utc=now,
            data_source=data_source,
            voltage_secondary_v=v_sec,
            voltage_primary_est_v=v_pri_est,
            t1_c=t1,
            t2_c=t2,
            t3_c=t3,
            t4_c=t4,
            avg_temp_c=avg_temp,
            max_temp_c=max_temp,
            max_temp_sensor=max_temp_sensor,
            comm_protocol=payload.communication.protocol,
            rssi=payload.communication.rssi,
            snr=payload.communication.snr,
            is_valid=True,
        )
        reading = TelemetryRepository.create(db, reading)

        # Update device & sensor live statuses
        device.status = "ONLINE"
        device.last_heartbeat_at = now
        device.last_packet_at = payload.timestamp
        device.packet_count += 1
        if payload.communication.rssi is not None:
            device.last_rssi = payload.communication.rssi
        if payload.communication.snr is not None:
            device.last_snr = payload.communication.snr

        sensor_values = {"T1": t1, "T2": t2, "T3": t3, "T4": t4, "V1": v_sec}
        for code, val in sensor_values.items():
            sensor = sensors.get(code)
            if not sensor:
                continue
            if val is None:
                sensor.status = "OFFLINE"
            else:
                sensor.last_reading_value = val
                sensor.last_reading_at = payload.timestamp
                if sensor.max_recorded_value is None or val > sensor.max_recorded_value:
                    sensor.max_recorded_value = val
                if code == "V1":
                    if val < transformer.voltage_critical_min_v or val > transformer.voltage_critical_max_v:
                        sensor.status = "CRITICAL"
                    elif val < transformer.voltage_min_v or val > transformer.voltage_max_v:
                        sensor.status = "WARNING"
                    else:
                        sensor.status = "ONLINE"
                else:
                    if val >= transformer.temp_critical_c:
                        sensor.status = "CRITICAL"
                    elif val >= transformer.temp_warning_c:
                        sensor.status = "WARNING"
                    else:
                        sensor.status = "ONLINE"
        db.commit()

        # Health Evaluation
        health_res = HealthScoringService.evaluate(
            transformer=transformer,
            reading=reading,
            recent_readings=recent_readings,
            device=device,
            now_utc=now,
        )
        health_row = TransformerHealthHistory(
            transformer_id=transformer.id,
            reading_id=reading.id,
            timestamp_utc=payload.timestamp,
            data_source=data_source,
            overall_score=health_res.overall_score,
            condition=health_res.condition,
            category=health_res.category,
            voltage_score=health_res.voltage_score,
            thermal_score=health_res.thermal_score,
            sensor_score=health_res.sensor_score,
            communication_score=health_res.communication_score,
            trend_score=health_res.trend_score,
            fault_risk_level=health_res.fault_risk_level,
            explanation=health_res.explanation,
            factors_json=json.dumps(health_res.factors),
        )
        db.add(health_row)

        # AI / Rule-Based Predictive Maintenance
        pred_res = _inference_engine.analyze(
            transformer=transformer,
            reading=reading,
            recent_readings=recent_readings,
            device=device,
        )
        pred_row = Prediction(
            transformer_id=transformer.id,
            reading_id=reading.id,
            timestamp_utc=payload.timestamp,
            data_source=data_source,
            inference_engine=pred_res.inference_engine,
            is_ml_model_used=pred_res.is_ml_model_used,
            data_sufficiency=pred_res.data_sufficiency,
            risk_level=pred_res.risk_level,
            risk_score=pred_res.risk_score,
            detected_anomalies_json=json.dumps(pred_res.detected_anomalies),
            contributing_sensors_json=json.dumps(pred_res.contributing_sensors),
            reasoning=pred_res.reasoning,
            recommended_action=pred_res.recommended_action,
            model_version=pred_res.model_version,
        )
        db.add(pred_row)
        db.commit()
        db.refresh(health_row)
        db.refresh(pred_row)

        # Alert Generation & Deduplication
        triggered_alerts = AlertService.evaluate_reading_alerts(
            db=db,
            transformer=transformer,
            device=device,
            reading=reading,
            recent_readings=recent_readings,
            health=health_res,
            now_utc=now,
        )

        if broadcast:
            ws_payload: Dict[str, Any] = {
                "event": "telemetry_update",
                "data_source": data_source,
                "transformer_code": transformer.transformer_code,
                "device_code": device.device_code,
                "reading": {
                    "id": reading.id,
                    "timestamp_utc": reading.timestamp_utc.isoformat(),
                    "voltage_secondary_v": reading.voltage_secondary_v,
                    "voltage_primary_est_v": reading.voltage_primary_est_v,
                    "t1_c": reading.t1_c,
                    "t2_c": reading.t2_c,
                    "t3_c": reading.t3_c,
                    "t4_c": reading.t4_c,
                    "avg_temp_c": reading.avg_temp_c,
                    "max_temp_c": reading.max_temp_c,
                    "max_temp_sensor": reading.max_temp_sensor,
                    "rssi": reading.rssi,
                    "snr": reading.snr,
                    "comm_protocol": reading.comm_protocol,
                },
                "health": {
                    "overall_score": health_row.overall_score,
                    "condition": health_row.condition,
                    "category": health_row.category,
                    "explanation": health_row.explanation,
                },
                "prediction": {
                    "risk_level": pred_row.risk_level,
                    "risk_score": pred_row.risk_score,
                    "inference_engine": pred_row.inference_engine,
                },
                "new_alerts_count": len(triggered_alerts),
            }
            ws_manager.broadcast_from_thread(ws_payload)

        return TelemetryIngestResponse(
            status="accepted",
            duplicate=False,
            reading_id=reading.id,
            data_source=data_source,
            health_score=health_row.overall_score,
            condition=health_row.condition,
            alerts_triggered=len(triggered_alerts),
        )
