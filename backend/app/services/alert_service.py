import statistics
import uuid
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.alert import Alert
from app.models.device import Device
from app.models.telemetry import TelemetryReading
from app.models.transformer import Transformer
from app.repositories.alert_repo import AlertRepository
from app.services.health_service import HealthEvaluationResult


class AlertService:
    """Evaluates telemetry, health, and device connectivity to manage alerts with deduplication and hysteresis."""

    TEMP_HYSTERESIS_C = 2.0
    VOLT_HYSTERESIS_V = 0.08

    @classmethod
    def _upsert_alert(
        cls,
        db: Session,
        transformer_id: int,
        device_id: Optional[int],
        sensor_code: Optional[str],
        category: str,
        severity: str,
        title: str,
        description: str,
        current_value: Optional[float],
        threshold_value: Optional[float],
        unit: Optional[str],
        recommended_action: str,
        data_source: str,
        now_utc: datetime,
    ) -> Optional[Alert]:
        settings = get_settings()
        existing = AlertRepository.find_recent_matching(
            db,
            transformer_id=transformer_id,
            category=category,
            sensor_code=sensor_code,
            data_source=data_source,
            cooldown_seconds=settings.ALERT_COOLDOWN_SECONDS,
        )
        if existing:
            if existing.status in ("ACTIVE", "ACKNOWLEDGED"):
                existing.occurrence_count += 1
                existing.last_triggered_at = now_utc
                existing.current_value = current_value
                existing.description = description
                # Escalate severity if condition worsened
                if severity == "CRITICAL" and existing.severity != "CRITICAL":
                    existing.severity = "CRITICAL"
                    existing.title = title
                db.commit()
                db.refresh(existing)
                return None  # Deduplicated: do not emit as a brand-new alert spam
            # Within cooldown after resolution
            return None

        alert = Alert(
            alert_code=f"ALT-{uuid.uuid4().hex[:8].upper()}",
            transformer_id=transformer_id,
            device_id=device_id,
            sensor_code=sensor_code,
            category=category,
            severity=severity,
            title=title,
            description=description,
            current_value=current_value,
            threshold_value=threshold_value,
            unit=unit,
            recommended_action=recommended_action,
            data_source=data_source,
            status="ACTIVE",
            occurrence_count=1,
            first_triggered_at=now_utc,
            last_triggered_at=now_utc,
        )
        return AlertRepository.create(db, alert)

    @classmethod
    def _resolve_matching(
        cls,
        db: Session,
        transformer_id: int,
        category: str,
        sensor_code: Optional[str],
        data_source: str,
        now_utc: datetime,
    ) -> None:
        q = db.query(Alert).filter(
            Alert.transformer_id == transformer_id,
            Alert.category == category,
            Alert.data_source == data_source,
            Alert.status.in_(["ACTIVE", "ACKNOWLEDGED"]),
        )
        if sensor_code is not None:
            q = q.filter(Alert.sensor_code == sensor_code)
        else:
            q = q.filter(Alert.sensor_code.is_(None))
        for alert in q.all():
            alert.status = "RESOLVED"
            alert.resolved_at = now_utc
        db.commit()

    @classmethod
    def evaluate_reading_alerts(
        cls,
        db: Session,
        transformer: Transformer,
        device: Device,
        reading: TelemetryReading,
        recent_readings: List[TelemetryReading],
        health: HealthEvaluationResult,
        now_utc: Optional[datetime] = None,
    ) -> List[Alert]:
        now = now_utc or datetime.now(timezone.utc)
        triggered: List[Alert] = []
        src = reading.data_source

        # 1. Temperature alerts & sensor failure per T1..T4
        temps = {
            "T1": reading.t1_c,
            "T2": reading.t2_c,
            "T3": reading.t3_c,
            "T4": reading.t4_c,
        }
        for code, val in temps.items():
            if val is None:
                a = cls._upsert_alert(
                    db,
                    transformer.id,
                    device.id,
                    code,
                    "TEMPERATURE_SENSOR_FAILURE",
                    "WARNING",
                    f"Temperature Sensor {code} Offline",
                    f"Temperature sensor {code} failed to report a reading in the latest telemetry packet.",
                    None,
                    None,
                    "°C",
                    f"Sensor {code} has stopped reporting data. Inspect sensor wiring and communication.",
                    src,
                    now,
                )
                if a:
                    triggered.append(a)
                continue

            cls._resolve_matching(db, transformer.id, "TEMPERATURE_SENSOR_FAILURE", code, src, now)

            if val >= transformer.temp_critical_c:
                a = cls._upsert_alert(
                    db,
                    transformer.id,
                    device.id,
                    code,
                    "CRITICAL_TEMPERATURE",
                    "CRITICAL",
                    f"Critical Temperature on {code}",
                    f"Temperature Sensor {code} reached {val:.1f}°C (critical threshold {transformer.temp_critical_c:.1f}°C).",
                    val,
                    transformer.temp_critical_c,
                    "°C",
                    f"Immediately inspect cooling and reduce load on transformer zone monitored by {code}.",
                    src,
                    now,
                )
                if a:
                    triggered.append(a)
            elif val >= transformer.temp_warning_c:
                cls._resolve_matching(db, transformer.id, "CRITICAL_TEMPERATURE", code, src, now)
                a = cls._upsert_alert(
                    db,
                    transformer.id,
                    device.id,
                    code,
                    "HIGH_TEMPERATURE",
                    "WARNING",
                    f"High Temperature Warning on {code}",
                    f"Temperature Sensor {code} reached {val:.1f}°C (warning threshold {transformer.temp_warning_c:.1f}°C).",
                    val,
                    transformer.temp_warning_c,
                    "°C",
                    f"Inspect transformer zone {code} and verify cooling fan / airflow conditions.",
                    src,
                    now,
                )
                if a:
                    triggered.append(a)
            else:
                if val <= transformer.temp_critical_c - cls.TEMP_HYSTERESIS_C:
                    cls._resolve_matching(db, transformer.id, "CRITICAL_TEMPERATURE", code, src, now)
                if val <= transformer.temp_warning_c - cls.TEMP_HYSTERESIS_C:
                    cls._resolve_matching(db, transformer.id, "HIGH_TEMPERATURE", code, src, now)

        # 2. Voltage alerts & sensor failure
        v = reading.voltage_secondary_v
        if v is None:
            a = cls._upsert_alert(
                db,
                transformer.id,
                device.id,
                "V1",
                "VOLTAGE_SENSOR_FAILURE",
                "CRITICAL",
                "Voltage Sensor V1 Failure",
                "Secondary voltage sensor V1 returned no data.",
                None,
                None,
                "V",
                "Inspect ZMPT101B voltage sensor wiring and ADC pin on ESP32.",
                src,
                now,
            )
            if a:
                triggered.append(a)
        else:
            cls._resolve_matching(db, transformer.id, "VOLTAGE_SENSOR_FAILURE", "V1", src, now)
            if v > transformer.voltage_max_v:
                sev = "CRITICAL" if v >= transformer.voltage_critical_max_v else "WARNING"
                thresh = transformer.voltage_critical_max_v if sev == "CRITICAL" else transformer.voltage_max_v
                a = cls._upsert_alert(
                    db,
                    transformer.id,
                    device.id,
                    "V1",
                    "OVERVOLTAGE",
                    sev,
                    f"{'Critical ' if sev == 'CRITICAL' else ''}Overvoltage Detected",
                    f"Secondary voltage measured {v:.2f}V (limit {thresh:.2f}V on 6V secondary).",
                    v,
                    thresh,
                    "V",
                    "Inspect primary AC supply voltage regulation and secondary tap connections.",
                    src,
                    now,
                )
                if a:
                    triggered.append(a)
                cls._resolve_matching(db, transformer.id, "UNDERVOLTAGE", "V1", src, now)
            elif v < transformer.voltage_min_v:
                sev = "CRITICAL" if v <= transformer.voltage_critical_min_v else "WARNING"
                thresh = transformer.voltage_critical_min_v if sev == "CRITICAL" else transformer.voltage_min_v
                a = cls._upsert_alert(
                    db,
                    transformer.id,
                    device.id,
                    "V1",
                    "UNDERVOLTAGE",
                    sev,
                    f"{'Critical ' if sev == 'CRITICAL' else ''}Undervoltage Detected",
                    f"Secondary voltage dropped to {v:.2f}V (limit {thresh:.2f}V on 6V secondary).",
                    v,
                    thresh,
                    "V",
                    "Check feeder input voltage, primary fuse, and load connections.",
                    src,
                    now,
                )
                if a:
                    triggered.append(a)
                cls._resolve_matching(db, transformer.id, "OVERVOLTAGE", "V1", src, now)
            else:
                if v <= transformer.voltage_max_v - cls.VOLT_HYSTERESIS_V:
                    cls._resolve_matching(db, transformer.id, "OVERVOLTAGE", "V1", src, now)
                if v >= transformer.voltage_min_v + cls.VOLT_HYSTERESIS_V:
                    cls._resolve_matching(db, transformer.id, "UNDERVOLTAGE", "V1", src, now)

            recent_v = [r.voltage_secondary_v for r in (recent_readings + [reading])[-8:] if r.voltage_secondary_v is not None]
            if len(recent_v) >= 4:
                v_std = statistics.pstdev(recent_v)
                if v_std >= 0.25:
                    a = cls._upsert_alert(
                        db,
                        transformer.id,
                        device.id,
                        "V1",
                        "ABNORMAL_VOLTAGE_FLUCTUATION",
                        "WARNING",
                        "Abnormal Voltage Fluctuation",
                        f"Secondary voltage standard deviation reached {v_std:.2f}V across recent readings.",
                        round(v_std, 3),
                        0.25,
                        "V",
                        "Repeated voltage deviations detected. Inspect the input supply and transformer connections.",
                        src,
                        now,
                    )
                    if a:
                        triggered.append(a)
                elif v_std < 0.15:
                    cls._resolve_matching(db, transformer.id, "ABNORMAL_VOLTAGE_FLUCTUATION", "V1", src, now)

        # 3. LoRa Communication health
        if reading.comm_protocol.upper() == "LORA" and reading.rssi is not None and reading.rssi < -112.0:
            a = cls._upsert_alert(
                db,
                transformer.id,
                device.id,
                device.device_code,
                "LORA_COMMUNICATION_FAILURE",
                "WARNING",
                "Weak / Degraded LoRa Link",
                f"LoRa RSSI degraded to {reading.rssi:.1f} dBm (threshold -112.0 dBm).",
                reading.rssi,
                -112.0,
                "dBm",
                "Inspect LoRa antenna alignment, coax connection, and gateway line-of-sight.",
                src,
                now,
            )
            if a:
                triggered.append(a)
        elif reading.rssi is None or reading.rssi >= -108.0:
            cls._resolve_matching(db, transformer.id, "LORA_COMMUNICATION_FAILURE", device.device_code, src, now)

        # 4. Overall Transformer Health alert
        if health.overall_score < 50.0:
            a = cls._upsert_alert(
                db,
                transformer.id,
                device.id,
                None,
                "ABNORMAL_TRANSFORMER_HEALTH",
                "CRITICAL",
                "Critical Transformer Health Score",
                f"Overall health score dropped to {health.overall_score:.1f}/100 ({health.category}). {health.explanation}",
                health.overall_score,
                50.0,
                "pts",
                "Execute immediate field inspection of transformer thermal, voltage, and sensor subsystems.",
                src,
                now,
            )
            if a:
                triggered.append(a)
        elif health.overall_score < 75.0:
            a = cls._upsert_alert(
                db,
                transformer.id,
                device.id,
                None,
                "ABNORMAL_TRANSFORMER_HEALTH",
                "WARNING",
                "Degraded Transformer Health Score",
                f"Overall health score dropped to {health.overall_score:.1f}/100 ({health.category}). {health.explanation}",
                health.overall_score,
                75.0,
                "pts",
                "Review transformer health breakdown and schedule preventive inspection.",
                src,
                now,
            )
            if a:
                triggered.append(a)
        elif health.overall_score >= 78.0:
            cls._resolve_matching(db, transformer.id, "ABNORMAL_TRANSFORMER_HEALTH", None, src, now)

        # Resolve ESP32 offline alerts on valid incoming packet
        cls._resolve_matching(db, transformer.id, "ESP32_OFFLINE", device.device_code, src, now)
        return triggered

    @classmethod
    def trigger_device_offline_alert(
        cls,
        db: Session,
        transformer: Transformer,
        device: Device,
        data_source: str,
        reason: str,
        category: str = "ESP32_OFFLINE",
        now_utc: Optional[datetime] = None,
    ) -> Optional[Alert]:
        now = now_utc or datetime.now(timezone.utc)
        title = "ESP32 Acquisition Node Offline" if category == "ESP32_OFFLINE" else "LoRa Communication Interruption"
        action = (
            "Verify ESP32 power supply, microcontroller status, and LoRa transmitter module."
            if category == "ESP32_OFFLINE"
            else "Inspect LoRa gateway receiver, antenna link, and MQTT broker connectivity."
        )
        return cls._upsert_alert(
            db,
            transformer.id,
            device.id,
            device.device_code,
            category,
            "CRITICAL",
            title,
            reason,
            None,
            None,
            None,
            action,
            data_source,
            now,
        )
