from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class PredictionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    transformer_id: int
    reading_id: Optional[int]
    timestamp_utc: datetime
    data_source: str
    inference_engine: str
    is_ml_model_used: bool
    data_sufficiency: str
    risk_level: str
    risk_score: float
    detected_anomalies: List[str]
    contributing_sensors: List[str]
    reasoning: str
    recommended_action: str
    model_version: str


class PredictionBundleResponse(BaseModel):
    latest: Optional[PredictionResponse]
    history: List[PredictionResponse]
    model_disclaimer: str
