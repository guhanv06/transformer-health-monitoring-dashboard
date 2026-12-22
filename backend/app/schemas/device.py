from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class SensorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sensor_code: str
    transformer_id: int
    device_id: int
    sensor_type: str
    location_label: str
    unit: str
    calibration_offset: float
    calibration_scale: float
    calibration_note: Optional[str]
    warning_threshold: Optional[float]
    critical_threshold: Optional[float]
    status: str
    last_reading_value: Optional[float]
    max_recorded_value: Optional[float]
    last_reading_at: Optional[datetime]
    is_enabled: bool


class DeviceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    device_code: str
    transformer_id: int
    device_type: str
    name: str
    firmware_version: Optional[str]
    lora_module_id: Optional[str]
    status: str
    is_enabled: bool
    last_heartbeat_at: Optional[datetime]
    last_packet_at: Optional[datetime]
    packet_count: int
    packet_loss_count: int
    last_rssi: Optional[float]
    last_snr: Optional[float]
    created_at: datetime
    updated_at: datetime


class DeviceCreateRequest(BaseModel):
    device_code: str = Field(..., min_length=2, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    transformer_code: str = Field("TR-001", min_length=2, max_length=64)
    device_type: str = Field("ESP32", pattern=r"^(ESP32|LORA_GATEWAY)$")
    name: str = Field(..., min_length=2, max_length=128)
    firmware_version: Optional[str] = Field(None, max_length=64)
    lora_module_id: Optional[str] = Field(None, max_length=64)


class DeviceUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=128)
    firmware_version: Optional[str] = Field(None, max_length=64)
    lora_module_id: Optional[str] = Field(None, max_length=64)
    is_enabled: Optional[bool] = None


class DeviceManagementResponse(BaseModel):
    devices: List[DeviceResponse]
    sensors: List[SensorResponse]
    remote_ota_supported: bool = False
    remote_ota_note: str = (
        "Remote OTA firmware updates and hardware register writes are disabled because "
        "no physical OTA channel is connected."
    )
