from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.user import utcnow


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    device_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    transformer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("transformers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    device_type: Mapped[str] = mapped_column(String(32), nullable=False, default="ESP32")
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    firmware_version: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    lora_module_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="OFFLINE")
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    last_heartbeat_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_packet_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    packet_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    packet_loss_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_rssi: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    last_snr: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    metadata_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )


class Sensor(Base):
    __tablename__ = "sensors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    sensor_code: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    transformer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("transformers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    device_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sensor_type: Mapped[str] = mapped_column(String(32), nullable=False)  # TEMPERATURE | VOLTAGE
    location_label: Mapped[str] = mapped_column(String(128), nullable=False)
    unit: Mapped[str] = mapped_column(String(16), nullable=False)
    calibration_offset: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    calibration_scale: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    calibration_note: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    warning_threshold: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    critical_threshold: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="OFFLINE")
    last_reading_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    max_recorded_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    last_reading_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
