from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    alert_code: str
    transformer_id: int
    device_id: Optional[int]
    sensor_code: Optional[str]
    category: str
    severity: str
    title: str
    description: str
    current_value: Optional[float]
    threshold_value: Optional[float]
    unit: Optional[str]
    recommended_action: str
    data_source: str
    status: str
    occurrence_count: int
    first_triggered_at: datetime
    last_triggered_at: datetime
    acknowledged_by: Optional[int]
    acknowledged_at: Optional[datetime]
    resolved_at: Optional[datetime]


class AlertListResponse(BaseModel):
    items: List[AlertResponse]
    total: int
    active_count: int
    warning_count: int
    critical_count: int


class AlertAcknowledgeResponse(BaseModel):
    status: str
    alert: AlertResponse
