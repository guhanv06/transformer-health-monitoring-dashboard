import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.prediction import Prediction
from app.models.transformer import Transformer
from app.models.user import User
from app.schemas.prediction import PredictionBundleResponse, PredictionResponse

router = APIRouter(prefix="/predictions", tags=["AI Predictions"])


def _to_schema(p: Prediction) -> PredictionResponse:
    return PredictionResponse(
        id=p.id,
        transformer_id=p.transformer_id,
        reading_id=p.reading_id,
        timestamp_utc=p.timestamp_utc,
        data_source=p.data_source,
        inference_engine=p.inference_engine,
        is_ml_model_used=p.is_ml_model_used,
        data_sufficiency=p.data_sufficiency,
        risk_level=p.risk_level,
        risk_score=p.risk_score,
        detected_anomalies=json.loads(p.detected_anomalies_json),
        contributing_sensors=json.loads(p.contributing_sensors_json),
        reasoning=p.reasoning,
        recommended_action=p.recommended_action,
        model_version=p.model_version,
    )


@router.get("", response_model=PredictionBundleResponse)
def get_predictions(
    transformer_code: str = Query("TR-001"),
    data_source: Optional[str] = Query(None, pattern=r"^(HARDWARE|SIMULATION|ALL)$"),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tr = db.query(Transformer).filter(Transformer.transformer_code == transformer_code).first()
    if not tr:
        raise HTTPException(status_code=404, detail="Transformer not found")

    q = db.query(Prediction).filter(Prediction.transformer_id == tr.id)
    if data_source and data_source != "ALL":
        q = q.filter(Prediction.data_source == data_source)

    rows = q.order_by(desc(Prediction.timestamp_utc), desc(Prediction.id)).limit(limit).all()
    history = [_to_schema(r) for r in rows]

    return PredictionBundleResponse(
        latest=history[0] if history else None,
        history=history,
        model_disclaimer=(
            "Predictions combine deterministic Rule-Based Anomaly Detection (always active) with "
            "Scikit-Learn IsolationForest multivariate anomaly scoring once >= 30 baseline readings exist. "
            "Risk scores indicate anomaly severity, not a validated failure probability."
        ),
    )
