from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.user import utcnow


class TransformerHealthHistory(Base):
    __tablename__ = "transformer_health_history"
    __table_args__ = (
        Index("ix_health_transformer_ts", "transformer_id", "timestamp_utc"),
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

    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    condition: Mapped[str] = mapped_column(String(32), nullable=False)  # NORMAL | WARNING | CRITICAL | OFFLINE
    category: Mapped[str] = mapped_column(String(32), nullable=False)  # Excellent | Good | Warning | Critical | Severe

    voltage_score: Mapped[float] = mapped_column(Float, nullable=False)
    thermal_score: Mapped[float] = mapped_column(Float, nullable=False)
    sensor_score: Mapped[float] = mapped_column(Float, nullable=False)
    communication_score: Mapped[float] = mapped_column(Float, nullable=False)
    trend_score: Mapped[float] = mapped_column(Float, nullable=False)

    fault_risk_level: Mapped[str] = mapped_column(String(32), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    factors_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
