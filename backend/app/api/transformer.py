import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.health import TransformerHealthHistory
from app.models.system import AuditLog
from app.models.transformer import Transformer
from app.models.user import User
from app.schemas.transformer import (
    HealthSnapshotResponse,
    TransformerConfigUpdate,
    TransformerHealthBundleResponse,
    TransformerResponse,
)
from app.simulation.engine import simulation_engine

router = APIRouter(prefix="/transformer", tags=["Transformer & Health"])


def _health_to_schema(h: TransformerHealthHistory) -> HealthSnapshotResponse:
    factors = []
    if h.factors_json:
        try:
            factors = json.loads(h.factors_json)
        except Exception:
            factors = []
    return HealthSnapshotResponse(
        id=h.id,
        transformer_id=h.transformer_id,
        timestamp_utc=h.timestamp_utc,
        data_source=h.data_source,
        overall_score=h.overall_score,
        condition=h.condition,
        category=h.category,
        voltage_score=h.voltage_score,
        thermal_score=h.thermal_score,
        sensor_score=h.sensor_score,
        communication_score=h.communication_score,
        trend_score=h.trend_score,
        fault_risk_level=h.fault_risk_level,
        explanation=h.explanation,
        factors=factors,
    )


@router.get("/health", response_model=TransformerHealthBundleResponse)
def get_transformer_health(
    transformer_code: str = Query("TR-001"),
    data_source: Optional[str] = Query(None, pattern=r"^(HARDWARE|SIMULATION|ALL)$"),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tr = db.query(Transformer).filter(Transformer.transformer_code == transformer_code).first()
    if not tr:
        raise HTTPException(status_code=404, detail="Transformer not found")

    q = db.query(TransformerHealthHistory).filter(
        TransformerHealthHistory.transformer_id == tr.id
    )
    if data_source and data_source != "ALL":
        q = q.filter(TransformerHealthHistory.data_source == data_source)

    rows = q.order_by(desc(TransformerHealthHistory.timestamp_utc), desc(TransformerHealthHistory.id)).limit(limit).all()
    history = [_health_to_schema(r) for r in reversed(rows)]
    current_health = history[-1] if history else None
    sim_status = simulation_engine.status(db)

    return TransformerHealthBundleResponse(
        transformer=TransformerResponse.model_validate(tr),
        current_health=current_health,
        history=history,
        active_mode=sim_status.mode,
    )


@router.put("/config", response_model=TransformerResponse)
def update_transformer_config(
    payload: TransformerConfigUpdate,
    request: Request,
    transformer_code: str = Query("TR-001"),
    current_user: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    tr = db.query(Transformer).filter(Transformer.transformer_code == transformer_code).first()
    if not tr:
        raise HTTPException(status_code=404, detail="Transformer not found")

    updates = payload.model_dump(exclude_none=True)
    for k, v in updates.items():
        setattr(tr, k, v)

    db.add(
        AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action="UPDATE_TRANSFORMER_CONFIG",
            resource_type="transformer",
            resource_id=tr.transformer_code,
            details_json=json.dumps(updates),
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    db.refresh(tr)
    return TransformerResponse.model_validate(tr)
