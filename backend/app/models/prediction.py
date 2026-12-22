from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.user import utcnow


class Prediction(Base):
    __tablename__ = "predictions"
    __table_args__ = (
        Index("ix_predictions_transformer_ts", "transformer_id", "timestamp_utc"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    transformer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("transformers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reading_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("telemetry_readings.id", ondelete="SET NULL"), nullable=True
    )
    timestamp_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    data_source: Mapped[str] = mapped_column(String(32), nullable=False, default="HARDWARE")

    inference_engine: Mapped[str] = mapped_column(String(64), nullable=False)  # RULE_BASED_V1 | HYBRID_RULE_AND_SKLEARN_IF
    is_ml_model_used: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    data_sufficiency: Mapped[str] = mapped_column(String(32), nullable=False)  # SUFFICIENT | INSUFFICIENT_DATA

    risk_level: Mapped[str] = mapped_column(String(32), nullable=False)  # Low | Moderate | High | Critical
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    detected_anomalies_json: Mapped[str] = mapped_column(Text, nullable=False)
    contributing_sensors_json: Mapped[str] = mapped_column(Text, nullable=False)
    reasoning: Mapped[str] = mapped_column(Text, nullable=False)
    recommended_action: Mapped[str] = mapped_column(Text, nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False, default="1.0.0")
