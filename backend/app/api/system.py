import json
from datetime import datetime, timezone
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import desc, text
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.config import get_settings
from app.core.database import get_db
from app.models.device import Device
from app.models.system import AuditLog, SystemSetting
from app.models.user import User
from app.mqtt.mqtt_client import mqtt_ingestor
from app.services.websocket_manager import ws_manager
from app.simulation.engine import simulation_engine

router = APIRouter(prefix="/system", tags=["System"])


class SettingUpdate(BaseModel):
    value: Any


@router.get("/status")
def get_system_status(db: Session = Depends(get_db)):
    settings = get_settings()
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    sim = simulation_engine.status(db)
    devices = db.query(Device).all()
    return {
        "status": "healthy" if db_ok else "degraded",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "display_timezone": settings.DISPLAY_TIMEZONE,
        "database_connected": db_ok,
        "mqtt": {
            "enabled": settings.MQTT_ENABLED,
            "connected": mqtt_ingestor.connected,
            "broker_host": settings.MQTT_BROKER_HOST,
            "broker_port": settings.MQTT_BROKER_PORT,
            "topic": settings.MQTT_TOPIC,
            "messages_received": mqtt_ingestor.messages_received,
            "messages_rejected": mqtt_ingestor.messages_rejected,
            "last_error": mqtt_ingestor.last_error,
        },
        "websocket_clients": ws_manager.active_count,
        "active_mode": sim.mode,
        "simulation_running": sim.running,
        "devices_online": sum(1 for d in devices if d.status == "ONLINE"),
        "devices_total": len(devices),
    }


@router.get("/settings")
def list_settings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.query(SystemSetting).order_by(SystemSetting.key).all()
    return [
        {
            "key": r.key,
            "value": json.loads(r.value_json),
            "category": r.category,
            "description": r.description,
            "updated_at": r.updated_at,
        }
        for r in rows
    ]


@router.put("/settings/{key}")
def update_setting(
    key: str,
    payload: SettingUpdate,
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    row = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if not row:
        raise HTTPException(status_code=404, detail="Setting key not found")
    row.value_json = json.dumps(payload.value)
    row.updated_by = current_user.id
    db.add(
        AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action="UPDATE_SYSTEM_SETTING",
            resource_type="setting",
            resource_id=key,
            details_json=row.value_json,
        )
    )
    db.commit()
    return {"key": row.key, "value": payload.value}


@router.get("/audit-logs")
def list_audit_logs(
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    rows = db.query(AuditLog).order_by(desc(AuditLog.timestamp_utc)).limit(limit).all()
    return [
        {
            "id": r.id,
            "username": r.username,
            "action": r.action,
            "resource_type": r.resource_type,
            "resource_id": r.resource_id,
            "details_json": r.details_json,
            "ip_address": r.ip_address,
            "timestamp_utc": r.timestamp_utc,
        }
        for r in rows
    ]
