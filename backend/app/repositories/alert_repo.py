from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple

from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.models.alert import Alert


class AlertRepository:
    @staticmethod
    def find_recent_matching(
        db: Session,
        transformer_id: int,
        category: str,
        sensor_code: Optional[str],
        data_source: str,
        cooldown_seconds: int = 60,
    ) -> Optional[Alert]:
        q = db.query(Alert).filter(
            Alert.transformer_id == transformer_id,
            Alert.category == category,
            Alert.data_source == data_source,
        )
        if sensor_code is not None:
            q = q.filter(Alert.sensor_code == sensor_code)
        else:
            q = q.filter(Alert.sensor_code.is_(None))

        active = q.filter(Alert.status.in_(["ACTIVE", "ACKNOWLEDGED"])).first()
        if active:
            return active

        cutoff = datetime.now(timezone.utc) - timedelta(seconds=cooldown_seconds)
        recent_resolved = (
            q.filter(Alert.status == "RESOLVED", Alert.last_triggered_at >= cutoff)
            .order_by(desc(Alert.last_triggered_at))
            .first()
        )
        return recent_resolved

    @staticmethod
    def create(db: Session, alert: Alert) -> Alert:
        db.add(alert)
        db.commit()
        db.refresh(alert)
        return alert

    @staticmethod
    def list_alerts(
        db: Session,
        transformer_id: Optional[int] = None,
        severity: Optional[str] = None,
        status: Optional[str] = None,
        start_utc: Optional[datetime] = None,
        end_utc: Optional[datetime] = None,
        data_source: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[List[Alert], int, int, int, int]:
        q = db.query(Alert)
        if transformer_id is not None:
            q = q.filter(Alert.transformer_id == transformer_id)
        if severity and severity != "ALL":
            q = q.filter(Alert.severity == severity)
        if status and status != "ALL":
            q = q.filter(Alert.status == status)
        if data_source and data_source != "ALL":
            q = q.filter(Alert.data_source == data_source)
        if start_utc:
            q = q.filter(Alert.last_triggered_at >= start_utc)
        if end_utc:
            q = q.filter(Alert.last_triggered_at <= end_utc)

        total = q.count()
        items = (
            q.order_by(desc(Alert.last_triggered_at), desc(Alert.id))
            .offset(offset)
            .limit(limit)
            .all()
        )

        active_q = db.query(Alert).filter(Alert.status == "ACTIVE")
        if transformer_id is not None:
            active_q = active_q.filter(Alert.transformer_id == transformer_id)
        active_count = active_q.count()
        warning_count = active_q.filter(Alert.severity == "WARNING").count()
        critical_count = active_q.filter(Alert.severity == "CRITICAL").count()

        return items, total, active_count, warning_count, critical_count

    @staticmethod
    def get_by_id(db: Session, alert_id: int) -> Optional[Alert]:
        return db.query(Alert).filter(Alert.id == alert_id).first()
