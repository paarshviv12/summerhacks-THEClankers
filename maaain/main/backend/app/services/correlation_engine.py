"""
Correlation Engine — cross-signal pattern detection.

Reads from HealthState only. Pure deterministic logic. No AI. No DB access.
Produces human-readable pattern strings for inclusion in insights/risks.
"""
import logging
from typing import Any

from app.models.health_state import HealthState

logger = logging.getLogger(__name__)


class CorrelationEngine:
    """Detects cross-signal behavioral patterns from Health State."""

    def detect_patterns(self, state: HealthState) -> list[str]:
        """
        Entry point. Returns list of causal correlation strings.
        All patterns derive exclusively from Health State.
        """
        patterns: list[str] = []
        patterns.extend(self._fatigue_cluster(state))
        patterns.extend(self._burnout_progression(state))
        patterns.extend(self._recovery_signals(state))
        patterns.extend(self._metabolic_risk_cluster(state))
        patterns.extend(self._volatility_warning(state))
        logger.info(
            "Correlation engine ran",
            extra={"user_id": state.user_id, "pattern_count": len(patterns)},
        )
        return patterns

    # ------------------------------------------------------------------
    # Pattern detectors
    # ------------------------------------------------------------------

    def _fatigue_cluster(self, state: HealthState) -> list[str]:
        """Low sleep + low activity compounding → fatigue cluster."""
        sleep = self._sleep(state)
        activity = self._activity(state)
        sleep_avg = sleep.get("rolling_avg_7d")
        act_avg = activity.get("rolling_avg_7d")
        patterns: list[str] = []
        if sleep_avg is not None and act_avg is not None:
            if sleep_avg < 6.0 and act_avg < 5000:
                patterns.append(
                    f"Fatigue cluster: sleep {sleep_avg:.1f}h (below 6h) + activity "
                    f"{act_avg:.0f} steps (below 5000) are compounding. Both must improve together."
                )
        return patterns

    def _burnout_progression(self, state: HealthState) -> list[str]:
        """Persistent sleep deficit + declining activity = burnout trajectory."""
        dev = state.deviation_metrics or {}
        sleep_consec = dev.get("sleep_consecutive_negative_days", 0)
        act_consec = dev.get("activity_consecutive_negative_days", 0)
        sleep_event = dev.get("sleep_event", "normal")
        sleep_trend = dev.get("sleep_trend", "stable")
        sleep_dev = dev.get("sleep_deviation", 0.0)
        patterns: list[str] = []

        if sleep_consec >= 3 and act_consec >= 2:
            patterns.append(
                f"Burnout progression: sleep below baseline for {sleep_consec} consecutive days, "
                f"activity declining for {act_consec} days. Compounding deficit."
            )

        if sleep_event == "crash_period":
            patterns.append(
                f"Sleep crash period: {sleep_consec} consecutive days at "
                f"{abs(sleep_dev):.1f}h below baseline. Intervention required."
            )

        if sleep_event == "baseline_shift":
            patterns.append(
                "Sleep baseline shift: chronic below-baseline pattern exceeding 7 days. "
                "Recalibration of sleep target may be needed."
            )

        if sleep_trend == "decreasing" and act_consec >= 1:
            patterns.append(
                "Sleep trend worsening while activity declining — high burnout acceleration risk."
            )

        return patterns

    def _recovery_signals(self, state: HealthState) -> list[str]:
        """Detect recovery trajectory when both signals improve."""
        dev = state.deviation_metrics or {}
        sleep_event = dev.get("sleep_event", "normal")
        act_event = dev.get("activity_event", "normal")
        sleep_trend = dev.get("sleep_trend", "stable")
        act_trend = dev.get("activity_trend", "stable")
        patterns: list[str] = []

        if sleep_event == "recovery_phase" and act_event == "recovery_phase":
            patterns.append(
                "Recovery phase active: both sleep and activity trending upward. Maintain momentum."
            )
        elif sleep_event == "recovery_phase":
            patterns.append(
                "Sleep recovering. Reinforce with increased activity to accelerate full recovery."
            )
        elif sleep_trend == "increasing" and act_trend == "increasing":
            patterns.append(
                "Both sleep and activity improving — positive trajectory confirmed."
            )

        return patterns

    def _metabolic_risk_cluster(self, state: HealthState) -> list[str]:
        """Low sleep + low activity sustained → metabolic window opens."""
        sleep = self._sleep(state)
        activity = self._activity(state)
        dev = state.deviation_metrics or {}
        sleep_avg = sleep.get("rolling_avg_7d")
        act_avg = activity.get("rolling_avg_7d")
        sleep_consec = dev.get("sleep_consecutive_negative_days", 0)
        patterns: list[str] = []

        if sleep_avg is not None and act_avg is not None:
            if sleep_avg < 6.5 and act_avg < 6000 and sleep_consec >= 3:
                patterns.append(
                    f"Metabolic risk window: sleep {sleep_avg:.1f}h + activity {act_avg:.0f} steps "
                    f"sustained for {sleep_consec} days. Elevated metabolic stress."
                )

        return patterns

    def _volatility_warning(self, state: HealthState) -> list[str]:
        """High sleep variance = inconsistent schedule = circadian disruption."""
        sleep = self._sleep(state)
        stddev = sleep.get("consistency_stddev_7d", 0.0)
        avg = sleep.get("rolling_avg_7d", 0.0)
        patterns: list[str] = []

        if avg > 0 and stddev / avg > 0.25:
            patterns.append(
                f"Sleep schedule volatile (±{stddev:.1f}h variation). "
                "Inconsistent timing disrupts circadian rhythm even if total hours are adequate."
            )

        return patterns

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _sleep(self, state: HealthState) -> dict[str, Any]:
        return (state.habits or {}).get("sleep", {})

    def _activity(self, state: HealthState) -> dict[str, Any]:
        return (state.habits or {}).get("activity", {})
