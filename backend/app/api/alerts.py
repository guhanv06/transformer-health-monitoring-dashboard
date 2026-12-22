import json
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.system import AuditLog
from app.models.transformer import Transformer
from app.models.user import User
from app.repositories.alert_repo import AlertRepository
from app.schemas.alert import AlertAcknowledgeResponse, AlertListResponse, AlertResponse

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("", response_model=AlertListResponse)
def list_alerts(
    transformer_code: str = Query("TR-001"),
    severity: Optional[str] = Query(None, pattern=r"^(INFO|WARNING|CRITICAL|ALL)$"),
    status_filter: Optional[str] = Query(None, alias="status", pattern=r"^(ACTIVE|ACKNOWLEDGED|RESOLVED|ALL)$"),
    data_source: Optional[str] = Query("ALL", pattern=r"^(HARDWARE|SIMULATION|ALL)$"),
    start: Optional[datetime] = Query(None),
    end: Optional[datetime] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tr = db.query(Transformer).filter(Transformer.transformer_code == transformer_code).first()
    if not tr:
        raise HTTPException(status_code=404, detail="Transformer not found")

    items, total, active_count, warning_count, critical_count = AlertRepository.list_alerts(
        db=db,
        transformer_id=tr.id,
        severity=severity,
        status=status_filter,
        start_utc=start,
        end_utc=end,
        data_source=data_source,
        limit=limit,
        offset=offset,
    )
    return AlertListResponse(
        items=[AlertResponse.model_validate(a) for a in items],
        total=total,
        active_count=active_count,
        warning_count=warning_count,
        critical_count=critical_count,
    )


@router.post("/{alert_id}/acknowledge", response_model=AlertAcknowledgeResponse)
def acknowledge_alert(
    alert_id: int,
    request: Request,
    current_user: User = Depends(require_roles("ADMIN", "ENGINEER")),
    db: Session = Depends(get_db),
):
    alert = AlertRepository.get_by_id(db, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    if alert.status == "ACTIVE":
        alert.status = "ACKNOWLEDGED"
        alert.acknowledged_by = current_user.id
        alert.acknowledged_at = datetime.now(timezone.utc)
        db.add(
            AuditLog(
                user_id=current_user.id,
                username=current_user.username,
                action="ACKNOWLEDGE_ALERT",
                resource_type="alert",
                resource_id=alert.alert_code,
                details_json=json.dumps({"alert_id": alert.id}),
                ip_address=request.client.host if request.client else None,
            )
        )
        db.commit()
        db.refresh(alert)

    return AlertAcknowledgeResponse(
        status="acknowledged",
        alert=AlertResponse.model_validate(alert),
    )


@router.post("/{alert_id}/resolve", response_model=AlertAcknowledgeResponse)
def resolve_alert(
    alert_id: int,
    request: Request,
    current_user: User = Depends(require_roles("ADMIN", "ENGINEER")),
    db: Session = Depends(get_db),
):
    alert = AlertRepository.get_by_id(db, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    alert.status = "RESOLVED"
    alert.resolved_at = datetime.now(timezone.utc)
    if alert.acknowledged_by is None:
        alert.acknowledged_by = current_user.id
        alert.acknowledged_at = alert.resolved_at
    db.add(
        AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action="RESOLVE_ALERT",
            resource_type="alert",
            resource_id=alert.alert_code,
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    db.refresh(alert)

    return AlertAcknowledgeResponse(
        status="resolved",
        alert=AlertResponse.model_validate(alert),
    )
