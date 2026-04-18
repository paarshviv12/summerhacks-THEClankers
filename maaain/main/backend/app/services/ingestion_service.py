"""
Ingestion Service — stores signals and triggers full re-analysis.

Pipeline on every ingest:
  1. Normalize payload → Signal
  2. Save Signal to DB
  3. StateService.update_state_from_signal() — recomputes habits/deviation metrics
  4. NAIAgent.analyze() — generates AI insights from updated state
  5. StateService.apply_ai_updates() — merges AI insights into state

This is the ONLY place NAI fires and the ONLY place state gets AI updates.
"""
import base64
import logging
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.ai.gemini_client import GeminiClient
from app.ai.nai_agent import NAIAgent
from app.core.config import settings
from app.models.signal import Signal
from app.schemas.ai_schema import MemorySummary, NAIResult
from app.schemas.health_schema import IngestLogRequest, IngestReportRequest, IngestResponse
from app.services.processing_service import ProcessingService
from app.services.state_service import HealthStateService
from app.utils.parsers import parse_report

logger = logging.getLogger(__name__)


class IngestionService:
    def __init__(self) -> None:
        self.processing = ProcessingService()
        self.state_service = HealthStateService()
        self.nai_agent = NAIAgent()

    def ingest_and_process(self, db: Session, payload: IngestLogRequest | IngestReportRequest) -> IngestResponse:
        stored_path = None
        signals = []

        if isinstance(payload, IngestLogRequest):
            signals.append(self.processing.normalize_log(payload))
        elif isinstance(payload, IngestReportRequest):
            stored_path = self._store_report(payload)
            signals.append(self.processing.normalize_report(payload, stored_path))
            parsed = parse_report(stored_path)
            for parsed_signal in parsed:
                signals.append(
                    self.processing.normalize_parsed_signal(
                        payload.user_id,
                        payload.source,
                        payload.confidence,
                        parsed_signal,
                    )
                )
        else:
            raise ValueError("Unsupported payload type")

        signal_ids: list[int] = []
        for signal_data in signals:
            signal = Signal(**signal_data.model_dump())
            db.add(signal)
            db.commit()
            db.refresh(signal)
            signal_ids.append(signal.id)
            # Step 3: Update deterministic habit/deviation metrics
            self.state_service.update_state_from_signal(db, signal)
            logger.info("Stored signal", extra={"user_id": signal.user_id, "signal_id": signal.id})

        if not signal_ids:
            raise ValueError("No signals produced from payload")

        # Step 4 & 5: NAI analysis + apply AI updates (after all signals stored)
        self._trigger_nai_analysis(db, payload.user_id)

        return IngestResponse(
            signal_id=signal_ids[0],
            signal_ids=signal_ids,
            stored_report_path=stored_path,
        )

    def ingest_log(self, db: Session, payload: IngestLogRequest) -> IngestResponse:
        return self.ingest_and_process(db, payload)

    def ingest_report(self, db: Session, payload: IngestReportRequest) -> IngestResponse:
        return self.ingest_and_process(db, payload)

    # ------------------------------------------------------------------
    # Private: NAI trigger
    # ------------------------------------------------------------------

    def _trigger_nai_analysis(self, db: Session, user_id: str) -> None:
        """
        Calls NAI with current state + recent signals.
        Applies AI insights/risk_updates to state.
        Skips gracefully if Gemini is unavailable (deterministic fallback keeps working).
        """
        gemini = GeminiClient()
        if not gemini.is_configured():
            logger.info(
                "Gemini not configured — skipping NAI analysis after ingest",
                extra={"user_id": user_id},
            )
            return

        try:
            state = self.state_service.get_or_create(db, user_id)
            state_dict = self.state_service.to_response(state).model_dump()
            recent_signals = self.state_service.get_recent_signals(db, user_id, days=7)
            recent_payload = [
                {
                    "id": s.id,
                    "type": s.type,
                    "value_numeric": s.value_numeric,
                    "value_text": s.value_text,
                    "unit": s.unit,
                    "timestamp": s.timestamp.isoformat(),
                }
                for s in recent_signals
            ]

            # Empty context — NAI gets state + signals, no chat context needed
            empty_context = {
                "lifestyle": {},
                "symptoms": [],
                "habits": [],
                "risk_flags": [],
            }

            nai_raw = self.nai_agent.analyze(
                health_state=state_dict,
                recent_signals=recent_payload,
                context=empty_context,
            )
            nai_result = NAIResult.model_validate(nai_raw)

            # Build a simple memory summary
            memory = MemorySummary(
                high_level=f"Signal ingested. Re-analyzed at {datetime.utcnow().strftime('%Y-%m-%d %H:%M')} UTC.",
                signals=[s.type for s in recent_signals[:5]],
                risks=list(nai_result.risk_updates.keys()),
                updated_at=datetime.utcnow(),
            )

            self.state_service.apply_ai_updates(
                db=db,
                state=state,
                nai_result=nai_result.model_dump(),
                memory_summary=memory.model_dump(),
            )
            logger.info(
                "NAI analysis applied after ingest",
                extra={"user_id": user_id, "insights": len(nai_result.insights)},
            )
        except Exception as exc:
            # Never let NAI failure break the ingest response
            logger.warning(
                "NAI analysis failed after ingest — state still updated deterministically",
                extra={"user_id": user_id, "error": str(exc)},
            )

    def _store_report(self, payload: IngestReportRequest) -> str:
        reports_dir = Path(settings.reports_dir)
        reports_dir.mkdir(parents=True, exist_ok=True)
        safe_name = payload.file_name.replace("/", "_")
        file_path = reports_dir / safe_name

        content = base64.b64decode(payload.content_base64.encode("utf-8"))
        with open(file_path, "wb") as handle:
            handle.write(content)

        logger.info("Report stored", extra={"file_path": str(file_path)})
        return str(file_path)
