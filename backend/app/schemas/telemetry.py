import math
from datetime import datetime, timezone
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TemperaturesPayload(BaseModel):
    T1: Optional[float] = Field(None, description="Temperature sensor 1 in Celsius")
    T2: Optional[float] = Field(None, description="Temperature sensor 2 in Celsius")
    T3: Optional[float] = Field(None, description="Temperature sensor 3 in Celsius")
    T4: Optional[float] = Field(None, description="Temperature sensor 4 in Celsius")

    @field_validator("T1", "T2", "T3", "T4")
    @classmethod
    def check_finite_temp(cls, v: Optional[float]) -> Optional[float]:
        if v is None:
            return None
        if not math.isfinite(v):
            raise ValueError("Temperature value must be a finite number")
        if v < -40.0 or v > 200.0:
            raise ValueError(f"Temperature {v}°C outside valid physical sensor range [-40, 200]°C")
        return round(v, 2)


class CommunicationPayload(BaseModel):
    protocol: str = Field("LoRa", max_length=32)
    rssi: Optional[float] = Field(None, ge=-150.0, le=0.0)
    snr: Optional[float] = Field(None, ge=-30.0, le=30.0)
    packet_seq: Optional[int] = Field(None, ge=0)


class TelemetryIngestRequest(BaseModel):
    transformer_id: str = Field(..., min_length=2, max_length=64)
    device_id: str = Field(..., min_length=2, max_length=64)
    message_id: Optional[str] = Field(None, max_length=128)
    timestamp: datetime
    voltage: Optional[float] = Field(None, description="Measured secondary-side voltage in Volts AC (6V nominal)")
    temperatures: TemperaturesPayload
    communication: CommunicationPayload = Field(default_factory=CommunicationPayload)

    @field_validator("voltage")
    @classmethod
    def check_finite_voltage(cls, v: Optional[float]) -> Optional[float]:
        if v is None:
            return None
        if not math.isfinite(v):
            raise ValueError("Voltage value must be a finite number")
        if v < 0.0 or v > 25.0:
            raise ValueError(
                f"Secondary voltage {v}V outside valid 6V-nominal sensor range [0.0, 25.0]V"
            )
        return round(v, 3)

    @field_validator("timestamp")
    @classmethod
    def normalize_timestamp(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            return v.replace(tzinfo=timezone.utc)
        return v.astimezone(timezone.utc)


class TelemetryReadingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    transformer_id: int
    transformer_code: Optional[str] = None
    device_id: int
    device_code: Optional[str] = None
    message_id: Optional[str] = None
    timestamp_utc: datetime
    received_at_utc: datetime
    data_source: Literal["HARDWARE", "SIMULATION"]
    voltage_secondary_v: Optional[float]
    voltage_primary_est_v: Optional[float]
    t1_c: Optional[float]
    t2_c: Optional[float]
    t3_c: Optional[float]
    t4_c: Optional[float]
    avg_temp_c: Optional[float]
    max_temp_c: Optional[float]
    max_temp_sensor: Optional[str]
    comm_protocol: str
    rssi: Optional[float]
    snr: Optional[float]
    is_valid: bool


class TelemetryHistoryResponse(BaseModel):
    items: List[TelemetryReadingResponse]
    total: int
    page: int
    page_size: int
    summary: Dict[str, Optional[float]]


class TelemetryIngestResponse(BaseModel):
    status: str
    duplicate: bool = False
    reading_id: Optional[int] = None
    data_source: str
    health_score: Optional[float] = None
    condition: Optional[str] = None
    alerts_triggered: int = 0
