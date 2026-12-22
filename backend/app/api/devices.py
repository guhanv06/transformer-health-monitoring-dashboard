import json

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.device import Device, Sensor
from app.models.system import AuditLog
from app.models.transformer import Transformer
from app.models.user import User
from app.schemas.device import (
    DeviceCreateRequest,
    DeviceManagementResponse,
    DeviceResponse,
    DeviceUpdateRequest,
    SensorResponse,
)

router = APIRouter(prefix="/devices", tags=["Device Management"])


@router.get("", response_model=DeviceManagementResponse)
def list_devices_and_sensors(
    transformer_code: str = Query("TR-001"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tr = db.query(Transformer).filter(Transformer.transformer_code == transformer_code).first()
    if not tr:
        raise HTTPException(status_code=404, detail="Transformer not found")

    devices = db.query(Device).filter(Device.transformer_id == tr.id).order_by(Device.id).all()
    sensors = db.query(Sensor).filter(Sensor.transformer_id == tr.id).order_by(Sensor.id).all()
    return DeviceManagementResponse(
        devices=[DeviceResponse.model_validate(d) for d in devices],
        sensors=[SensorResponse.model_validate(s) for s in sensors],
    )


@router.post("", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED)
def register_device(
    payload: DeviceCreateRequest,
    request: Request,
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    tr = db.query(Transformer).filter(Transformer.transformer_code == payload.transformer_code).first()
    if not tr:
        raise HTTPException(status_code=404, detail="Transformer not found")

    if db.query(Device).filter(Device.device_code == payload.device_code).first():
        raise HTTPException(status_code=409, detail="Device code already registered")

    device = Device(
        device_code=payload.device_code,
        transformer_id=tr.id,
        device_type=payload.device_type,
        name=payload.name,
        firmware_version=payload.firmware_version,
        lora_module_id=payload.lora_module_id,
        status="OFFLINE",
        is_enabled=True,
    )
    db.add(device)
    db.flush()
    db.add(
        AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action="REGISTER_DEVICE",
            resource_type="device",
            resource_id=device.device_code,
            details_json=json.dumps(payload.model_dump()),
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    db.refresh(device)
    return DeviceResponse.model_validate(device)


@router.patch("/{device_code}", response_model=DeviceResponse)
def update_device(
    device_code: str,
    payload: DeviceUpdateRequest,
    request: Request,
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    device = db.query(Device).filter(Device.device_code == device_code).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    updates = payload.model_dump(exclude_none=True)
    for k, v in updates.items():
        setattr(device, k, v)
    if payload.is_enabled is False:
        device.status = "DISABLED"
    elif payload.is_enabled is True and device.status == "DISABLED":
        device.status = "OFFLINE"

    db.add(
        AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action="UPDATE_DEVICE",
            resource_type="device",
            resource_id=device.device_code,
            details_json=json.dumps(updates),
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    db.refresh(device)
    return DeviceResponse.model_validate(device)
