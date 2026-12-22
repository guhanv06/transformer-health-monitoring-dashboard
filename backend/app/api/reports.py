from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.transformer import Transformer
from app.models.user import User
from app.services.report_service import ReportService

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/preview")
def preview_report(
    transformer_code: str = Query("TR-001"),
    period: str = Query("daily", pattern=r"^(daily|weekly|monthly|custom)$"),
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
        period=period,
        start_utc=start,
        end_utc=end,
        data_source=data_source,
    )
    report.pop("readings", None)
    return report


@router.get("/download")
def download_report(
    transformer_code: str = Query("TR-001"),
    period: str = Query("daily", pattern=r"^(daily|weekly|monthly|custom)$"),
    format: str = Query("pdf", pattern=r"^(pdf|csv)$"),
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
        period=period,
        start_utc=start,
        end_utc=end,
        data_source=data_source,
    )
    filename = f"transformer_report_{transformer_code}_{period}.{format}"

    if format == "csv":
        data = ReportService.generate_csv(report)
        return Response(
            content=data,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    pdf_bytes = ReportService.generate_pdf(report)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
