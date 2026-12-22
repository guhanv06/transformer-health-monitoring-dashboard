from datetime import datetime
from sqlalchemy import Boolean, DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.user import utcnow


class Transformer(Base):
    __tablename__ = "transformers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    transformer_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    location: Mapped[str] = mapped_column(String(128), nullable=False, default="Substation Bay 1")
    transformer_type: Mapped[str] = mapped_column(String(32), nullable=False, default="SINGLE_PHASE")

    # Step-down configuration: 230V AC primary -> 6V AC secondary
    nominal_primary_voltage: Mapped[float] = mapped_column(Float, nullable=False, default=230.0)
    nominal_secondary_voltage: Mapped[float] = mapped_column(Float, nullable=False, default=6.0)

    # Configurable thresholds for 6V secondary sensor and 4 temperature channels
    voltage_min_v: Mapped[float] = mapped_column(Float, nullable=False, default=5.4)
    voltage_max_v: Mapped[float] = mapped_column(Float, nullable=False, default=6.6)
    voltage_critical_min_v: Mapped[float] = mapped_column(Float, nullable=False, default=5.0)
    voltage_critical_max_v: Mapped[float] = mapped_column(Float, nullable=False, default=7.0)

    temp_warning_c: Mapped[float] = mapped_column(Float, nullable=False, default=55.0)
    temp_critical_c: Mapped[float] = mapped_column(Float, nullable=False, default=70.0)
    temp_differential_warning_c: Mapped[float] = mapped_column(Float, nullable=False, default=10.0)

    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )
