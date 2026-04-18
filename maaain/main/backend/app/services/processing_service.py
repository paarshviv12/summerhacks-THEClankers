import logging
from datetime import datetime
from typing import Any, Dict

from app.schemas.health_schema import IngestLogRequest, IngestReportRequest, SignalCreate

logger = logging.getLogger(__name__)


class ProcessingService:
    _UNIT_MAP = {
        "hour": "hours",
        "hours": "hours",
        "hr": "hours",
        "hrs": "hours",
        "step": "steps",
        "steps": "steps",
    }

    def normalize_log(self, payload: IngestLogRequest) -> SignalCreate:
        logger.info("Normalizing log input", extra={"user_id": payload.user_id, "type": payload.type})
        value_numeric, value_text, unit = self._normalize_payload(
            payload.type,
            payload.value_numeric,
            payload.value_text,
            payload.unit,
        )
        return SignalCreate(
            user_id=payload.user_id,
            timestamp=payload.timestamp or datetime.utcnow(),
            type=payload.type,
            value_numeric=value_numeric,
            value_text=value_text,
            unit=unit,
            source=payload.source,
            confidence=payload.confidence,
        )

    def normalize_report(self, payload: IngestReportRequest, stored_path: str) -> SignalCreate:
        logger.info("Normalizing report input", extra={"user_id": payload.user_id, "report_type": payload.report_type})
        value_numeric, value_text, unit = self._normalize_payload(
            "lab",
            None,
            f"{payload.report_type}:{payload.file_name}",
            "report",
        )
        return SignalCreate(
            user_id=payload.user_id,
            timestamp=payload.timestamp or datetime.utcnow(),
            type="lab",
            value_numeric=value_numeric,
            value_text=value_text,
            unit=unit,
            source=payload.source,
            confidence=payload.confidence,
        )

    def normalize_parsed_signal(
        self,
        user_id: str,
        source: str,
        confidence: float,
        parsed: Dict[str, Any],
    ) -> SignalCreate:
        signal_type = parsed.get("type")
        value_numeric = parsed.get("value_numeric")
        value_text = parsed.get("value_text")
        unit = parsed.get("unit")
        timestamp = parsed.get("timestamp")
        logger.info("Normalizing parsed signal", extra={"user_id": user_id, "type": signal_type})
        normalized_numeric, normalized_text, normalized_unit = self._normalize_payload(
            signal_type,
            value_numeric,
            value_text,
            unit,
        )
        return SignalCreate(
            user_id=user_id,
            timestamp=timestamp or datetime.utcnow(),
            type=signal_type,
            value_numeric=normalized_numeric,
            value_text=normalized_text,
            unit=normalized_unit,
            source=source,
            confidence=confidence,
        )

    def _normalize_payload(
        self,
        signal_type: str,
        value_numeric: float | None,
        value_text: str | None,
        unit: str | None,
    ) -> tuple[float | None, str | None, str]:
        if signal_type not in {"sleep", "lab", "activity", "mood"}:
            raise ValueError(f"Invalid signal type: {signal_type}")

        if unit is None or not str(unit).strip():
            raise ValueError("Unit is required")

        cleaned_unit = self._normalize_unit(str(unit))

        if signal_type in {"sleep", "activity"} and value_numeric is None:
            raise ValueError(f"{signal_type} requires numeric value")

        if signal_type == "mood" and value_text is None and value_numeric is None:
            raise ValueError("mood requires value_text or value_numeric")

        logger.info(
            "Normalized payload",
            extra={"type": signal_type, "unit": cleaned_unit},
        )
        return value_numeric, value_text, cleaned_unit

    def _normalize_unit(self, unit: str) -> str:
        unit_key = unit.strip().lower()
        return self._UNIT_MAP.get(unit_key, unit.strip())
