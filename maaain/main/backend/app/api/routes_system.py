import logging
from datetime import datetime

from fastapi import APIRouter, HTTPException
from sqlalchemy import text

from app.ai.gemini_client import GeminiClient
from app.core.database import db_session
from app.models.health_state import HealthState
from app.models.signal import Signal

logger = logging.getLogger(__name__)

router = APIRouter(tags=["system"])


@router.get("/health")
def health() -> dict:
    timestamp = datetime.utcnow().isoformat()
    database_status = "failed"
    ai_status = "fallback"
    status = "down"

    try:
        with db_session() as db:
            db.execute(text("SELECT 1"))
            database_status = "connected"
    except Exception as exc:
        logger.exception("Health check database failure", extra={"error": str(exc)})

    try:
        ai_status = "available" if GeminiClient().is_configured() else "fallback"
    except Exception as exc:
        logger.exception("Health check AI failure", extra={"error": str(exc)})
        ai_status = "fallback"

    if database_status == "connected" and ai_status == "available":
        status = "ok"
    elif database_status == "connected":
        status = "degraded"
    else:
        status = "down"

    return {
        "status": status,
        "database": database_status,
        "ai": ai_status,
        "timestamp": timestamp,
    }


@router.get("/system/status")
def system_status() -> dict:
    try:
        with db_session() as db:
            signals_count = db.query(Signal).count()
            last_update_row = db.query(HealthState.last_updated).order_by(HealthState.last_updated.desc()).first()
            last_update = last_update_row[0].isoformat() if last_update_row and last_update_row[0] else None

            pipeline = "ready" if signals_count > 0 else "partial"
            state_engine = "active" if last_update else "inactive"

            return {
                "pipeline": pipeline,
                "state_engine": state_engine,
                "last_update": last_update,
                "signals_count": signals_count,
            }
    except Exception as exc:
        logger.exception("System status failure", extra={"error": str(exc)})
        raise HTTPException(status_code=500, detail="System status unavailable") from exc
