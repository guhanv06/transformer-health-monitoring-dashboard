import json

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.system import AuditLog
from app.models.user import User
from app.schemas.simulation import SimulationStartRequest, SimulationStatusResponse
from app.simulation.engine import simulation_engine

router = APIRouter(prefix="/simulation", tags=["Simulation"])


@router.get("/status", response_model=SimulationStatusResponse)
def get_simulation_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return simulation_engine.status(db)


@router.post("/start", response_model=SimulationStatusResponse)
def start_simulation(
    payload: SimulationStartRequest,
    request: Request,
    current_user: User = Depends(require_roles("ADMIN", "ENGINEER")),
    db: Session = Depends(get_db),
):
    res = simulation_engine.start(
        scenario=payload.scenario,
        speed=payload.speed,
        transformer_code=payload.transformer_code,
    )
    db.add(
        AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action="START_SIMULATION",
            resource_type="simulation",
            details_json=json.dumps(payload.model_dump()),
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    return res


@router.post("/stop", response_model=SimulationStatusResponse)
def stop_simulation(
    request: Request,
    current_user: User = Depends(require_roles("ADMIN", "ENGINEER")),
    db: Session = Depends(get_db),
):
    res = simulation_engine.stop()
    db.add(
        AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action="STOP_SIMULATION",
            resource_type="simulation",
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    return res


@router.post("/reset", response_model=SimulationStatusResponse)
def reset_simulation(
    request: Request,
    current_user: User = Depends(require_roles("ADMIN", "ENGINEER")),
    db: Session = Depends(get_db),
):
    res = simulation_engine.reset(db)
    db.add(
        AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action="RESET_SIMULATION",
            resource_type="simulation",
            ip_address=request.client.host if request.client else None,
        )
    )
    db.commit()
    return res
