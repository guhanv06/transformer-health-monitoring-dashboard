from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.user import utcnow


class TelemetryReading(Base):
    __tablename__ = "telemetry_readings"
    __table_args__ = (
        Index("ix_telemetry_transformer_ts", "transformer_id", "timestamp_utc"),
        Index("ix_telemetry_source_ts", "data_source", "timestamp_utc"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    transformer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("transformers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    device_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True
    )
    message_id: Mapped[Optional[str]] = mapped_column(String(128), unique=True, nullable=True, index=True)
    timestamp_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    received_at_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    data_source: Mapped[str] = mapped_column(String(32), nullable=False, default="HARDWARE")  # HARDWARE | SIMULATION

    # Secondary voltage measured by sensor (6V AC side) and derived primary equivalent (230V side)
    voltage_secondary_v: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    voltage_primary_est_v: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # 4 independent temperature sensors in Celsius
    t1_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    t2_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    t3_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    t4_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    avg_temp_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    max_temp_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    max_temp_sensor: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)

    comm_protocol: Mapped[str] = mapped_column(String(32), nullable=False, default="LoRa")
    rssi: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    snr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    is_valid: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    validation_errors_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
