import json
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.device import Device, Sensor
from app.models.system import SystemSetting
from app.models.transformer import Transformer
from app.models.user import User


def seed_initial_data(db: Session) -> None:
    """Seed baseline users, transformer, ESP32/LoRa device, and 5 sensors if missing.

    Never seeds fabricated telemetry readings so real vs simulated separation stays strict.
    """
    settings = get_settings()

    default_users = [
        (
            settings.DEFAULT_ADMIN_USERNAME,
            "admin@transformer-iot.local",
            "System Administrator",
            settings.DEFAULT_ADMIN_PASSWORD,
            "ADMIN",
        ),
        (
            settings.DEFAULT_ENGINEER_USERNAME,
            "engineer@transformer-iot.local",
            "Substation Engineer",
            settings.DEFAULT_ENGINEER_PASSWORD,
            "ENGINEER",
        ),
        (
            settings.DEFAULT_VIEWER_USERNAME,
            "viewer@transformer-iot.local",
            "Operations Viewer",
            settings.DEFAULT_VIEWER_PASSWORD,
            "VIEWER",
        ),
    ]

    for username, email, full_name, password, role in default_users:
        if not db.query(User).filter(User.username == username).first():
            db.add(
                User(
                    username=username,
                    email=email,
                    full_name=full_name,
                    hashed_password=hash_password(password),
                    role=role,
                    is_active=True,
                )
            )
    db.flush()

    transformer = (
        db.query(Transformer).filter(Transformer.transformer_code == "TR-001").first()
    )
    if not transformer:
        transformer = Transformer(
            transformer_code="TR-001",
            name="Distribution Transformer Unit 01 (230V/6V Lab Unit)",
            location="Substation Bay A - Feeder 01",
            transformer_type="SINGLE_PHASE",
            nominal_primary_voltage=230.0,
            nominal_secondary_voltage=6.0,
            voltage_min_v=5.4,
            voltage_max_v=6.6,
            voltage_critical_min_v=5.0,
            voltage_critical_max_v=7.0,
            temp_warning_c=55.0,
            temp_critical_c=70.0,
            temp_differential_warning_c=10.0,
            is_active=True,
        )
        db.add(transformer)
        db.flush()

    device = db.query(Device).filter(Device.device_code == "ESP32-001").first()
    if not device:
        device = Device(
            device_code="ESP32-001",
            transformer_id=transformer.id,
            device_type="ESP32",
            name="ESP32 Edge Acquisition Node #1",
            firmware_version="v1.4.2-edge-ai",
            lora_module_id="SX1278-LORA-01",
            status="OFFLINE",
            is_enabled=True,
            packet_count=0,
            packet_loss_count=0,
            metadata_json=json.dumps(
                {
                    "mcu": "ESP32-WROOM-32",
                    "lora_freq_mhz": 433.0,
                    "sampling_interval_sec": 2,
                }
            ),
        )
        db.add(device)
        db.flush()

    sensor_specs = [
        ("T1", "TEMPERATURE", "Primary Winding Zone", "°C", 55.0, 70.0, "DS18B20 / NTC calibrated 0.0 offset"),
        ("T2", "TEMPERATURE", "Core Lamination Stack", "°C", 55.0, 70.0, "DS18B20 / NTC calibrated 0.0 offset"),
        ("T3", "TEMPERATURE", "Secondary Winding / Enclosure", "°C", 55.0, 70.0, "DS18B20 / NTC calibrated 0.0 offset"),
        ("T4", "TEMPERATURE", "Ambient / Terminal Block", "°C", 50.0, 65.0, "DS18B20 ambient reference"),
        ("V1", "VOLTAGE", "6V AC Secondary Winding Output", "V", 6.6, 7.0, "ZMPT101B calibrated to 6V AC secondary"),
    ]

    for code, stype, label, unit, warn_t, crit_t, note in sensor_specs:
        exists = (
            db.query(Sensor)
            .filter(
                Sensor.transformer_id == transformer.id,
                Sensor.sensor_code == code,
            )
            .first()
        )
        if not exists:
            db.add(
                Sensor(
                    sensor_code=code,
                    transformer_id=transformer.id,
                    device_id=device.id,
                    sensor_type=stype,
                    location_label=label,
                    unit=unit,
                    calibration_offset=0.0,
                    calibration_scale=1.0,
                    calibration_note=note,
                    warning_threshold=warn_t,
                    critical_threshold=crit_t,
                    status="OFFLINE",
                    is_enabled=True,
                )
            )

    default_settings = [
        ("display_timezone", json.dumps("Asia/Kolkata"), "display", "Local UI display timezone"),
        ("telemetry_retention_days", json.dumps(settings.TELEMETRY_RETENTION_DAYS), "storage", "Historical retention window in days"),
        ("device_heartbeat_timeout_seconds", json.dumps(settings.DEVICE_HEARTBEAT_TIMEOUT_SECONDS), "monitoring", "Seconds before ESP32 is marked offline"),
        ("alert_cooldown_seconds", json.dumps(settings.ALERT_COOLDOWN_SECONDS), "alerts", "Cooldown before re-triggering resolved alert"),
    ]
    for key, val_json, cat, desc_text in default_settings:
        if not db.query(SystemSetting).filter(SystemSetting.key == key).first():
            db.add(
                SystemSetting(
                    key=key,
                    value_json=val_json,
                    category=cat,
                    description=desc_text,
                )
            )

    db.commit()
