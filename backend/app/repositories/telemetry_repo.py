from datetime import datetime
from typing import Dict, List, Optional, Tuple

from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app.models.telemetry import TelemetryReading


class TelemetryRepository:
    @staticmethod
    def get_by_message_id(db: Session, message_id: str) -> Optional[TelemetryReading]:
        return (
            db.query(TelemetryReading)
            .filter(TelemetryReading.message_id == message_id)
            .first()
        )

    @staticmethod
    def get_by_device_and_timestamp(
        db: Session, device_id: int, timestamp_utc: datetime, data_source: str
    ) -> Optional[TelemetryReading]:
        return (
            db.query(TelemetryReading)
            .filter(
                TelemetryReading.device_id == device_id,
                TelemetryReading.timestamp_utc == timestamp_utc,
                TelemetryReading.data_source == data_source,
            )
            .first()
        )

    @staticmethod
    def create(db: Session, reading: TelemetryReading) -> TelemetryReading:
        db.add(reading)
        db.commit()
        db.refresh(reading)
        return reading

    @staticmethod
    def get_latest(
        db: Session,
        transformer_id: int,
        data_source: Optional[str] = None,
    ) -> Optional[TelemetryReading]:
        q = db.query(TelemetryReading).filter(
            TelemetryReading.transformer_id == transformer_id
        )
        if data_source:
            q = q.filter(TelemetryReading.data_source == data_source)
        return q.order_by(desc(TelemetryReading.timestamp_utc), desc(TelemetryReading.id)).first()

    @staticmethod
    def get_recent(
        db: Session,
        transformer_id: int,
        limit: int = 60,
        data_source: Optional[str] = None,
    ) -> List[TelemetryReading]:
        q = db.query(TelemetryReading).filter(
            TelemetryReading.transformer_id == transformer_id
        )
        if data_source:
            q = q.filter(TelemetryReading.data_source == data_source)
        rows = (
            q.order_by(desc(TelemetryReading.timestamp_utc), desc(TelemetryReading.id))
            .limit(limit)
            .all()
        )
        return list(reversed(rows))

    @staticmethod
    def query_history(
        db: Session,
        transformer_id: int,
        start_utc: Optional[datetime] = None,
        end_utc: Optional[datetime] = None,
        data_source: Optional[str] = None,
        only_abnormal: bool = False,
        temp_threshold: Optional[float] = None,
        v_min: Optional[float] = None,
        v_max: Optional[float] = None,
        page: int = 1,
        page_size: int = 50,
    ) -> Tuple[List[TelemetryReading], int, Dict[str, Optional[float]]]:
        q = db.query(TelemetryReading).filter(
            TelemetryReading.transformer_id == transformer_id
        )
        if start_utc:
            q = q.filter(TelemetryReading.timestamp_utc >= start_utc)
        if end_utc:
            q = q.filter(TelemetryReading.timestamp_utc <= end_utc)
        if data_source and data_source != "ALL":
            q = q.filter(TelemetryReading.data_source == data_source)

        if only_abnormal and temp_threshold is not None and v_min is not None and v_max is not None:
            q = q.filter(
                (TelemetryReading.max_temp_c >= temp_threshold)
                | (TelemetryReading.voltage_secondary_v < v_min)
                | (TelemetryReading.voltage_secondary_v > v_max)
                | (TelemetryReading.is_valid.is_(False))
            )

        total = q.count()

        agg = q.with_entities(
            func.avg(TelemetryReading.voltage_secondary_v),
            func.min(TelemetryReading.voltage_secondary_v),
            func.max(TelemetryReading.voltage_secondary_v),
            func.avg(TelemetryReading.avg_temp_c),
            func.min(TelemetryReading.avg_temp_c),
            func.max(TelemetryReading.max_temp_c),
        ).first()

        summary = {
            "avg_voltage": round(float(agg[0]), 3) if agg and agg[0] is not None else None,
            "min_voltage": round(float(agg[1]), 3) if agg and agg[1] is not None else None,
            "max_voltage": round(float(agg[2]), 3) if agg and agg[2] is not None else None,
            "avg_temperature": round(float(agg[3]), 2) if agg and agg[3] is not None else None,
            "min_temperature": round(float(agg[4]), 2) if agg and agg[4] is not None else None,
            "max_temperature": round(float(agg[5]), 2) if agg and agg[5] is not None else None,
        }

        items = (
            q.order_by(desc(TelemetryReading.timestamp_utc), desc(TelemetryReading.id))
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        return items, total, summary
