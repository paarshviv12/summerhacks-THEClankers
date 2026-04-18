import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.health_schema import IngestLogRequest, IngestReportRequest, IngestResponse
from app.services.ingestion_service import IngestionService

router = APIRouter(prefix="/ingest", tags=["ingest"])
service = IngestionService()
logger = logging.getLogger(__name__)


@router.post("/log", response_model=IngestResponse)
def ingest_log(payload: IngestLogRequest, db: Session = Depends(get_db)) -> IngestResponse:
    try:
        return service.ingest_log(db, payload)
    except ValueError as exc:
        logger.exception("Ingest log failure", extra={"error": str(exc), "user_id": payload.user_id})
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/report", response_model=IngestResponse)
def ingest_report(payload: IngestReportRequest, db: Session = Depends(get_db)) -> IngestResponse:
    try:
        return service.ingest_report(db, payload)
    except ValueError as exc:
        logger.exception("Ingest report failure", extra={"error": str(exc), "user_id": payload.user_id})
        raise HTTPException(status_code=400, detail=str(exc)) from exc
