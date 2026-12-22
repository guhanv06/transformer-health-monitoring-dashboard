from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class TransformerConfigUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=128)
    location: Optional[str] = Field(None, min_length=2, max_length=128)
    nominal_primary_voltage: Optional[float] = Field(None, gt=0.0, le=50000.0)
    nominal_secondary_voltage: Optional[float] = Field(None, gt=0.0, le=1000.0)
    voltage_min_v: Optional[float] = Field(None, ge=0.0, le=1000.0)
    voltage_max_v: Optional[float] = Field(None, gt=0.0, le=1000.0)
    voltage_critical_min_v: Optional[float] = Field(None, ge=0.0, le=1000.0)
    voltage_critical_max_v: Optional[float] = Field(None, gt=0.0, le=1000.0)
    temp_warning_c: Optional[float] = Field(None, gt=0.0, le=180.0)
    temp_critical_c: Optional[float] = Field(None, gt=0.0, le=200.0)
    temp_differential_warning_c: Optional[float] = Field(None, gt=0.0, le=100.0)


class TransformerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    transformer_code: str
    name: str
    location: str
    transformer_type: str
    nominal_primary_voltage: float
    nominal_secondary_voltage: float
    voltage_min_v: float
    voltage_max_v: float
    voltage_critical_min_v: float
    voltage_critical_max_v: float
    temp_warning_c: float
    temp_critical_c: float
    temp_differential_warning_c: float
    is_active: bool
    updated_at: datetime


class HealthSnapshotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    transformer_id: int
    timestamp_utc: datetime
    data_source: str
    overall_score: float
    condition: str
    category: str
    voltage_score: float
    thermal_score: float
    sensor_score: float
    communication_score: float
    trend_score: float
    fault_risk_level: str
    explanation: str
    factors: List[str] = []


class TransformerHealthBundleResponse(BaseModel):
    transformer: TransformerResponse
    current_health: Optional[HealthSnapshotResponse]
    history: List[HealthSnapshotResponse]
    active_mode: str
