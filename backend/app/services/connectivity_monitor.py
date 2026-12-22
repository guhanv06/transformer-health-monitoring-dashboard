from datetime import datetime, timedelta, timezone
from typing import List

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.device import Device, Sensor
from app.models.transformer import Transformer
from app.services.alert_service import AlertService


def check_device_heartbeats(db: Session, now_utc: datetime | None = None) -> List[str]:
    """Marks devices OFFLINE if heartbeat exceeds timeout and emits ESP32_OFFLINE alert."""
    settings = get_settings()
    now = now_utc or datetime.now(timezone.utc)
    cutoff = now - timedelta(seconds=settings.DEVICE_HEARTBEAT_TIMEOUT_SECONDS)

    timed_out_codes: List[str] = []
    devices = db.query(Device).filter(Device.is_enabled.is_(True)).all()
    for dev in devices:
        if dev.status == "ONLINE" and dev.last_heartbeat_at is not None:
            hb = dev.last_heartbeat_at
            if hb.tzinfo is None:
                hb = hb.replace(tzinfo=timezone.utc)
            if hb < cutoff:
                dev.status = "OFFLINE"
                sensors = db.query(Sensor).filter(Sensor.device_id == dev.id).all()
                for s in sensors:
                    s.status = "OFFLINE"
                tr = db.query(Transformer).filter(Transformer.id == dev.transformer_id).first()
                if tr:
                    AlertService.trigger_device_offline_alert(
                        db,
                        tr,
                        dev,
                        data_source="HARDWARE",
                        reason=f"Device {dev.device_code} missed heartbeat for >{settings.DEVICE_HEARTBEAT_TIMEOUT_SECONDS}s.",
                        category="ESP32_OFFLINE",
                        now_utc=now,
                    )
                timed_out_codes.append(dev.device_code)
    db.commit()
    return timed_out_codes
