from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, verify_device_or_operator_auth
from app.core.config import get_settings
from app.core.database import get_db
from app.core.rate_limit import enforce_rate_limit
from app.models.device import Device
from app.models.transformer import Transformer
from app.models.user import User
from app.repositories.telemetry_repo import TelemetryRepository
from app.schemas.telemetry import (
    TelemetryHistoryResponse,
    TelemetryIngestRequest,
    TelemetryIngestResponse,
    TelemetryReadingResponse,
)
from app.services.report_service import ReportService
from app.services.telemetry_pipeline import TelemetryPipelineService

router = APIRouter(prefix="/telemetry", tags=["Telemetry"])

WINDOW_DELTAS = {
    "15m": timedelta(minutes=15),
    "1h": timedelta(hours=1),
    "6h": timedelta(hours=6),
    "24h": timedelta(hours=24),
    "7d": timedelta(days=7),
}


def _to_response(r, tr_code: str, dev_map: dict[int, str]) -> TelemetryReadingResponse:
    return TelemetryReadingResponse(
        id=r.id,
        transformer_id=r.transformer_id,
        transformer_code=tr_code,
        device_id=r.device_id,
        device_code=dev_map.get(r.device_id),
        message_id=r.message_id,
        timestamp_utc=r.timestamp_utc,
        received_at_utc=r.received_at_utc,
        data_source=r.data_source,
        voltage_secondary_v=r.voltage_secondary_v,
        voltage_primary_est_v=r.voltage_primary_est_v,
        t1_c=r.t1_c,
        t2_c=r.t2_c,
        t3_c=r.t3_c,
        t4_c=r.t4_c,
        avg_temp_c=r.avg_temp_c,
        max_temp_c=r.max_temp_c,
        max_temp_sensor=r.max_temp_sensor,
        comm_protocol=r.comm_protocol,
        rssi=r.rssi,
        snr=r.snr,
        is_valid=r.is_valid,
    )


@router.post("", response_model=TelemetryIngestResponse, status_code=status.HTTP_201_CREATED)
def ingest_telemetry(
    payload: TelemetryIngestRequest,
    request: Request,
    _auth: str = Depends(verify_device_or_operator_auth),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    enforce_rate_limit(request, "telemetry", settings.TELEMETRY_RATE_LIMIT_PER_MINUTE)
    return TelemetryPipelineService.process_telemetry(
        db=db,
        payload=payload,
        data_source="HARDWARE",
        broadcast=True,
    )


@router.get("/latest", response_model=Optional[TelemetryReadingResponse])
def get_latest_telemetry(
    transformer_code: str = Query("TR-001"),
    data_source: Optional[str] = Query(None, pattern=r"^(HARDWARE|SIMULATION|ALL)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tr = db.query(Transformer).filter(Transformer.transformer_code == transformer_code).first()
    if not tr:
        raise HTTPException(status_code=404, detail="Transformer not found")

    src = None if (data_source is None or data_source == "ALL") else data_source
    reading = TelemetryRepository.get_latest(db, tr.id, data_source=src)
    if not reading:
        return None
    dev_map = {d.id: d.device_code for d in db.query(Device).filter(Device.transformer_id == tr.id).all()}
    return _to_response(reading, tr.transformer_code, dev_map)


@router.get("/history", response_model=TelemetryHistoryResponse)
def get_telemetry_history(
    transformer_code: str = Query("TR-001"),
    window: Optional[str] = Query(None, pattern=r"^(15m|1h|6h|24h|7d)$"),
    start: Optional[datetime] = Query(None),
    end: Optional[datetime] = Query(None),
    data_source: Optional[str] = Query("ALL", pattern=r"^(HARDWARE|SIMULATION|ALL)$"),
    only_abnormal: bool = Query(False),
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tr = db.query(Transformer).filter(Transformer.transformer_code == transformer_code).first()
    if not tr:
        raise HTTPException(status_code=404, detail="Transformer not found")

    s_utc = start
    e_utc = end
    if window and not s_utc:
        e_utc = e_utc or datetime.now(timezone.utc)
        s_utc = e_utc - WINDOW_DELTAS[window]

    items, total, summary = TelemetryRepository.query_history(
        db=db,
        transformer_id=tr.id,
        start_utc=s_utc,
        end_utc=e_utc,
        data_source=data_source,
        only_abnormal=only_abnormal,
        temp_threshold=tr.temp_warning_c,
        v_min=tr.voltage_min_v,
        v_max=tr.voltage_max_v,
        page=page,
        page_size=page_size,
    )
    dev_map = {d.id: d.device_code for d in db.query(Device).filter(Device.transformer_id == tr.id).all()}
    return TelemetryHistoryResponse(
        items=[_to_response(r, tr.transformer_code, dev_map) for r in items],
        total=total,
        page=page,
        page_size=page_size,
        summary=summary,
    )


@router.get("/export")
def export_telemetry_csv(
    transformer_code: str = Query("TR-001"),
    start: Optional[datetime] = Query(None),
    end: Optional[datetime] = Query(None),
    data_source: str = Query("ALL", pattern=r"^(HARDWARE|SIMULATION|ALL)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tr = db.query(Transformer).filter(Transformer.transformer_code == transformer_code).first()
    if not tr:
        raise HTTPException(status_code=404, detail="Transformer not found")

    report = ReportService.build_report_data(
        db=db,
        transformer=tr,
        period="custom" if (start or end) else "weekly",
        start_utc=start,
        end_utc=end,
        data_source=data_source,
    )
    csv_bytes = ReportService.generate_csv(report)
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="telemetry_{transformer_code}.csv"'},
    )
