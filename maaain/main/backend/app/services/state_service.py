import logging
from datetime import datetime, timedelta
from statistics import mean, pstdev
from typing import Any

from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app.core.config import settings
from app.models.health_state import HealthState
from app.models.signal import Signal
from app.schemas.ai_schema import MemorySummary, NAIResult
from app.schemas.health_schema import HealthStateResponse

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Module-level deterministic helpers
# ---------------------------------------------------------------------------

def _compute_series_trend(values: list[float]) -> str:
    """Classify a sequence of values as increasing / decreasing / volatile / stable."""
    if len(values) < 3:
        return "insufficient_data"
    avg = mean(values)
    if avg == 0:
        return "stable"
    spread = pstdev(values) if len(values) > 1 else 0.0
    # Volatile if coefficient of variation > 30 %
    if spread / avg > 0.30:
        return "volatile"
    mid = len(values) // 2
    first_half = mean(values[:mid]) if mid > 0 else avg
    second_half = mean(values[mid:]) if mid < len(values) else avg
    delta = second_half - first_half
    threshold = max(avg * 0.08, 0.3)   # 8 % or 0.3 absolute, whichever is larger
    if delta < -threshold:
        return "decreasing"
    if delta > threshold:
        return "increasing"
    return "stable"


def _count_consecutive_below_baseline(history: list[dict[str, Any]], baseline: float) -> int:
    """Count consecutive entries (from most recent) where value < baseline."""
    count = 0
    for entry in reversed(history):
        val = entry.get("value")
        if val is not None and val < baseline:
            count += 1
        else:
            break
    return count


def _detect_event_type(deviation: float, consecutive_days: int, history: list[dict[str, Any]]) -> str:
    """Classify the current health event from drift magnitude and streak length."""
    if consecutive_days >= 7:
        return "baseline_shift"
    if consecutive_days >= 3 and deviation < -1.5:
        return "crash_period"
    history_values = [e["value"] for e in history[-5:] if "value" in e and e["value"] is not None]
    if len(history_values) >= 4:
        # Recovery: last value meaningfully higher than 4 entries ago AND deviation improving
        if history_values[-1] - history_values[0] > 0.5 and deviation > -0.5:
            return "recovery_phase"
    return "normal"


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------

class HealthStateService:

    def get_or_create(self, db: Session, user_id: str) -> HealthState:
        state = db.query(HealthState).filter(HealthState.user_id == user_id).first()
        if state:
            return state
        logger.info("Creating new health state", extra={"user_id": user_id})
        state = HealthState(
            user_id=user_id,
            state_version=1,
            biomarkers={},
            habits={},
            mental_state={},
            risk_scores={},
            conditions={},
            deviation_metrics={},
            ai_insights=[],
            ai_recommendations=[],
            ai_correlations=[],
            memory_summary={},
            last_updated=datetime.utcnow(),
        )
        db.add(state)
        db.commit()
        db.refresh(state)
        return state

    def update_state_from_signal(self, db: Session, signal: Signal) -> HealthState:
        state = self.get_or_create(db, signal.user_id)
        logger.info("Updating state from signal", extra={"user_id": signal.user_id, "type": signal.type})

        state.habits = state.habits or {}
        state.biomarkers = state.biomarkers or {}
        state.mental_state = state.mental_state or {}
        state.risk_scores = state.risk_scores or {}
        state.conditions = state.conditions or {}
        state.deviation_metrics = state.deviation_metrics or {}

        if signal.type == "sleep":
            self._update_sleep_metrics(db, state, signal.user_id)
        elif signal.type == "activity":
            self._update_activity_metrics(db, state, signal.user_id)
        elif signal.type == "mood":
            self._update_mood_metrics(state, signal)
        elif signal.type == "lab":
            self._update_lab_metrics(state, signal)

        state.state_version = (state.state_version or 0) + 1
        state.last_updated = datetime.utcnow()
        # Force SQLAlchemy to detect JSON mutations
        for col in ("habits", "biomarkers", "mental_state", "risk_scores", "deviation_metrics"):
            flag_modified(state, col)
        db.add(state)
        db.commit()
        db.refresh(state)
        return state

    def to_response(self, state: HealthState) -> HealthStateResponse:
        return HealthStateResponse(
            user_id=state.user_id,
            state_version=state.state_version or 1,
            biomarkers=state.biomarkers or {},
            habits=state.habits or {},
            mental_state=state.mental_state or {},
            risk_scores=state.risk_scores or {},
            conditions=state.conditions or {},
            deviation_metrics=state.deviation_metrics or {},
            ai_insights=state.ai_insights or [],
            ai_recommendations=state.ai_recommendations or [],
            ai_correlations=state.ai_correlations or [],
            memory_summary=state.memory_summary or {},
            last_updated=state.last_updated,
        )

    def apply_ai_updates(
        self,
        db: Session,
        state: HealthState,
        nai_result: dict,
        memory_summary: dict,
    ) -> HealthState:
        logger.info("Applying AI updates", extra={"user_id": state.user_id})
        validated_result = NAIResult.model_validate(nai_result)
        validated_memory = MemorySummary.model_validate(memory_summary)

        state.ai_insights = list(validated_result.insights)
        state.ai_recommendations = list(validated_result.recommendations)
        state.ai_correlations = list(validated_result.correlations)

        state.risk_scores = state.risk_scores or {}
        for key, value in validated_result.risk_updates.items():
            state.risk_scores[key] = value

        state.memory_summary = validated_memory.model_dump(mode="json")
        state.state_version = (state.state_version or 0) + 1
        state.last_updated = datetime.utcnow()
        for col in ("ai_insights", "ai_recommendations", "ai_correlations", "risk_scores", "memory_summary"):
            flag_modified(state, col)
        db.add(state)
        db.commit()
        db.refresh(state)
        return state

    def get_recent_signals(self, db: Session, user_id: str, days: int = 7) -> list[Signal]:
        cutoff = datetime.utcnow() - timedelta(days=days)
        return (
            db.query(Signal)
            .filter(Signal.user_id == user_id, Signal.timestamp >= cutoff)
            .order_by(Signal.timestamp.desc())
            .all()
        )

    # ------------------------------------------------------------------
    # Private: sleep metrics
    # ------------------------------------------------------------------

    def _update_sleep_metrics(self, db: Session, state: HealthState, user_id: str) -> None:
        window_days = settings.rolling_window_days
        cutoff = datetime.utcnow() - timedelta(days=window_days)
        values = (
            db.query(Signal)
            .filter(
                Signal.user_id == user_id,
                Signal.type == "sleep",
                Signal.timestamp >= cutoff,
                Signal.value_numeric.isnot(None),
            )
            .order_by(Signal.timestamp.asc())
            .all()
        )
        numeric_values = [s.value_numeric for s in values if s.value_numeric is not None]
        rolling_avg = mean(numeric_values) if numeric_values else 0.0
        consistency = pstdev(numeric_values) if len(numeric_values) > 1 else 0.0

        baseline_avg, baseline_ready = self._compute_baseline(db, user_id, "sleep")
        deviation = rolling_avg - baseline_avg if baseline_ready else 0.0

        state.habits["sleep"] = {
            "rolling_avg_7d": rolling_avg,
            "rolling_count_7d": len(numeric_values),
            "consistency_stddev_7d": consistency,
            "baseline": baseline_avg,
            "baseline_ready": baseline_ready,
        }
        state.deviation_metrics["sleep_deviation"] = deviation

        # Append to history for trend chart (keep last 30)
        history: list[dict] = state.habits.get("sleep_history", [])
        if values:
            latest = values[-1]
            history.append({"timestamp": latest.timestamp.isoformat(), "value": latest.value_numeric})
            history = history[-30:]
        state.habits["sleep_history"] = history

        # Time-series intelligence
        history_values = [e["value"] for e in history if "value" in e and e["value"] is not None]
        sleep_trend = _compute_series_trend(history_values)
        consecutive_neg = _count_consecutive_below_baseline(history, baseline_avg) if baseline_ready else 0
        event = _detect_event_type(deviation, consecutive_neg, history)

        state.deviation_metrics["sleep_trend"] = sleep_trend
        state.deviation_metrics["sleep_consecutive_negative_days"] = consecutive_neg
        state.deviation_metrics["sleep_event"] = event

        logger.info(
            "Sleep metrics updated",
            extra={
                "user_id": user_id,
                "rolling_avg": rolling_avg,
                "deviation": deviation,
                "trend": sleep_trend,
                "consecutive_negative": consecutive_neg,
                "event": event,
            },
        )

    # ------------------------------------------------------------------
    # Private: activity metrics
    # ------------------------------------------------------------------

    def _update_activity_metrics(self, db: Session, state: HealthState, user_id: str) -> None:
        window_days = settings.rolling_window_days
        cutoff = datetime.utcnow() - timedelta(days=window_days)
        values = (
            db.query(Signal)
            .filter(
                Signal.user_id == user_id,
                Signal.type == "activity",
                Signal.timestamp >= cutoff,
                Signal.value_numeric.isnot(None),
            )
            .order_by(Signal.timestamp.asc())
            .all()
        )
        numeric_values = [s.value_numeric for s in values if s.value_numeric is not None]
        rolling_avg = mean(numeric_values) if numeric_values else 0.0

        baseline_avg, baseline_ready = self._compute_baseline(db, user_id, "activity")
        deviation = rolling_avg - baseline_avg if baseline_ready else 0.0

        state.habits["activity"] = {
            "rolling_avg_7d": rolling_avg,
            "rolling_count_7d": len(numeric_values),
            "baseline": baseline_avg,
            "baseline_ready": baseline_ready,
        }
        state.deviation_metrics["activity_deviation"] = deviation

        # Append to history for trend chart (keep last 30)
        history: list[dict] = state.habits.get("activity_history", [])
        if values:
            latest = values[-1]
            history.append({"timestamp": latest.timestamp.isoformat(), "value": latest.value_numeric})
            history = history[-30:]
        state.habits["activity_history"] = history

        # Time-series intelligence
        history_values = [e["value"] for e in history if "value" in e and e["value"] is not None]
        activity_trend = _compute_series_trend(history_values)
        consecutive_neg = _count_consecutive_below_baseline(history, baseline_avg) if baseline_ready else 0
        event = _detect_event_type(deviation, consecutive_neg, history)

        state.deviation_metrics["activity_trend"] = activity_trend
        state.deviation_metrics["activity_consecutive_negative_days"] = consecutive_neg
        state.deviation_metrics["activity_event"] = event

        logger.info(
            "Activity metrics updated",
            extra={
                "user_id": user_id,
                "rolling_avg": rolling_avg,
                "deviation": deviation,
                "trend": activity_trend,
                "consecutive_negative": consecutive_neg,
                "event": event,
            },
        )

    def _update_mood_metrics(self, state: HealthState, signal: Signal) -> None:
        state.mental_state["mood"] = {
            "last_value_text": signal.value_text,
            "last_value_numeric": signal.value_numeric,
            "unit": signal.unit,
            "timestamp": signal.timestamp.isoformat(),
        }

    def _update_lab_metrics(self, state: HealthState, signal: Signal) -> None:
        labs = state.biomarkers.get("labs", [])
        labs.append(
            {
                "value_numeric": signal.value_numeric,
                "value_text": signal.value_text,
                "unit": signal.unit,
                "timestamp": signal.timestamp.isoformat(),
            }
        )
        state.biomarkers["labs"] = labs

    def _compute_baseline(self, db: Session, user_id: str, signal_type: str) -> tuple[float, bool]:
        baseline_size = settings.baseline_window_size
        baseline_signals = (
            db.query(Signal)
            .filter(
                Signal.user_id == user_id,
                Signal.type == signal_type,
                Signal.value_numeric.isnot(None),
            )
            .order_by(Signal.timestamp.asc())
            .limit(baseline_size)
            .all()
        )
        numeric_values = [s.value_numeric for s in baseline_signals if s.value_numeric is not None]
        if not numeric_values:
            return 0.0, False
        baseline_avg = mean(numeric_values)
        baseline_ready = len(numeric_values) >= baseline_size
        return baseline_avg, baseline_ready
