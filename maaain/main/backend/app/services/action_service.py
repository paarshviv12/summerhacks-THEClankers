"""
Action Engine — derives all outputs from Health State.

Rules:
- Pure deterministic logic. No AI. No DB access.
- Every output must be traceable to a state field.
- Outputs are ranked, causal, and minimal (top 2-3).
"""
import logging
from typing import Any

from app.models.health_state import HealthState
from app.schemas.ai_schema import OutputJSON, RankedRisk
from app.services.correlation_engine import CorrelationEngine

logger = logging.getLogger(__name__)

_correlation_engine = CorrelationEngine()


# ---------------------------------------------------------------------------
# Thresholds (single source of truth)
# ---------------------------------------------------------------------------

_SLEEP_LOW = 6.0            # hours
_SLEEP_CRITICAL = 5.0       # hours
_SLEEP_DEV_WARN = -1.0      # deviation threshold
_SLEEP_DEV_CRITICAL = -1.5  # deviation threshold
_ACTIVITY_LOW = 5000.0      # steps
_ACTIVITY_VERY_LOW = 3000.0 # steps
_ACTIVITY_DEV_WARN = -1000.0
_BURNOUT_PERSISTENCE_CAP = 14  # days — cap for persistence factor


# ---------------------------------------------------------------------------
# Public service
# ---------------------------------------------------------------------------

class ActionService:
    """Derives insights and risks from Health State. Pure deterministic logic."""

    def get_insights(self, state: HealthState) -> dict[str, Any]:
        sleep = _sleep(state)
        activity = _activity(state)
        dev = state.deviation_metrics or {}

        avg_sleep = sleep.get("rolling_avg_7d")
        avg_activity = activity.get("rolling_avg_7d")

        if avg_sleep is None and avg_activity is None:
            return {"status": "not_ready", "reason": "Insufficient data to compute insights"}

        issues: list[dict] = []
        confidence = _compute_confidence(state)

        # — Sleep issues —
        if avg_sleep is not None:
            sleep_dev = dev.get("sleep_deviation", 0.0)
            sleep_consec = dev.get("sleep_consecutive_negative_days", 0)
            sleep_trend = dev.get("sleep_trend", "stable")
            sleep_event = dev.get("sleep_event", "normal")

            if avg_sleep < _SLEEP_LOW:
                severity = 0.9 if avg_sleep < _SLEEP_CRITICAL else 0.65
                persistence = min(sleep_consec / _BURNOUT_PERSISTENCE_CAP, 1.0)
                msg = _causal_message(
                    root=f"Sleep {avg_sleep:.1f}h average (below {_SLEEP_LOW}h threshold)",
                    duration=sleep_consec,
                    deviation=sleep_dev,
                    action="Prioritise sleep before adjusting other habits.",
                )
                issues.append({"severity": severity, "persistence": persistence, "impact": 0.9, "message": msg})

            if sleep_dev < _SLEEP_DEV_WARN:
                severity = 0.8 if sleep_dev < _SLEEP_DEV_CRITICAL else 0.5
                persistence = min(sleep_consec / _BURNOUT_PERSISTENCE_CAP, 1.0)
                msg = _causal_message(
                    root=f"Sleep {abs(sleep_dev):.1f}h below personal baseline",
                    duration=sleep_consec,
                    deviation=sleep_dev,
                    action="Restore baseline sleep before other interventions.",
                )
                issues.append({"severity": severity, "persistence": persistence, "impact": 0.8, "message": msg})

            if sleep_event == "crash_period":
                issues.append({
                    "severity": 0.95, "persistence": 1.0, "impact": 0.9,
                    "message": f"Sleep crash period: {sleep_consec} consecutive days below baseline. Immediate correction needed.",
                })
            elif sleep_event == "baseline_shift":
                issues.append({
                    "severity": 0.7, "persistence": 1.0, "impact": 0.7,
                    "message": "Sleep baseline shift detected — chronic pattern suggests lifestyle change is required, not a quick fix.",
                })
            elif sleep_event == "recovery_phase":
                issues.append({
                    "severity": -0.2, "persistence": 0.0, "impact": 0.0,
                    "message": "Sleep actively recovering — maintain current pattern.",
                })

            if sleep_trend == "decreasing":
                issues.append({
                    "severity": 0.6, "persistence": 0.5, "impact": 0.7,
                    "message": f"Sleep trending downward over the last 7 days. Intervene before deficit deepens.",
                })
            elif sleep_trend == "volatile":
                issues.append({
                    "severity": 0.4, "persistence": 0.3, "impact": 0.5,
                    "message": "Sleep schedule inconsistent. Irregular timing impairs recovery even if total hours look acceptable.",
                })

        # — Activity issues —
        if avg_activity is not None:
            act_dev = dev.get("activity_deviation", 0.0)
            act_consec = dev.get("activity_consecutive_negative_days", 0)
            act_trend = dev.get("activity_trend", "stable")
            act_event = dev.get("activity_event", "normal")

            if avg_activity < _ACTIVITY_LOW:
                severity = 0.8 if avg_activity < _ACTIVITY_VERY_LOW else 0.5
                msg = _causal_message(
                    root=f"Activity {avg_activity:.0f} steps (below {int(_ACTIVITY_LOW)} threshold)",
                    duration=act_consec,
                    deviation=act_dev,
                    action="Target 5000+ steps daily. Start with 20 min walks.",
                )
                issues.append({"severity": severity, "persistence": min(act_consec / 14, 1.0), "impact": 0.6, "message": msg})

            if act_event == "recovery_phase":
                issues.append({
                    "severity": -0.1, "persistence": 0.0, "impact": 0.0,
                    "message": "Activity recovering — reinforce with consistent daily movement.",
                })

            if act_trend == "decreasing" and avg_activity is not None and avg_activity < _ACTIVITY_LOW:
                issues.append({
                    "severity": 0.5, "persistence": 0.4, "impact": 0.5,
                    "message": f"Activity declining ({avg_activity:.0f} steps avg, trend downward). Compound risk with sleep deficit.",
                })

        # — Correlations (cross-signal patterns) —
        correlation_patterns = _correlation_engine.detect_patterns(state)
        for pattern in correlation_patterns:
            issues.append({"severity": 0.5, "persistence": 0.5, "impact": 0.6, "message": pattern})

        # — Merge AI insights (lower priority, already validated upstream) —
        ai_insights = list(state.ai_insights or [])
        ai_recs = list(state.ai_recommendations or [])

        ranked = _rank_issues(issues)

        logger.info(
            "Insights computed",
            extra={"user_id": state.user_id, "issues": len(issues), "ranked": len(ranked), "confidence": confidence},
        )
        return {
            "status": "ok",
            "confidence": confidence,
            "insights": ranked + ai_insights,
            "recommendations": _top_recommendations(issues) + ai_recs,
            "correlations": correlation_patterns,
        }

    def get_risks(self, state: HealthState) -> dict[str, Any]:
        sleep = _sleep(state)
        activity = _activity(state)
        dev = state.deviation_metrics or {}

        avg_sleep = sleep.get("rolling_avg_7d")
        avg_activity = activity.get("rolling_avg_7d")

        if avg_sleep is None and avg_activity is None:
            return {"status": "not_ready", "reason": "Insufficient data to compute risks"}

        confidence = _compute_confidence(state)

        # Burnout (persistence model)
        burnout_score, burnout_confidence, burnout_contributors, burnout_trend = _compute_burnout(state)

        # Disease risks (rule-based)
        disease_risks = _compute_disease_risks(state, confidence)

        # Correlation patterns added to context
        correlations = _correlation_engine.detect_patterns(state)

        logger.info(
            "Risks computed",
            extra={
                "user_id": state.user_id,
                "burnout_score": burnout_score,
                "burnout_trend": burnout_trend,
                "disease_count": len(disease_risks),
                "confidence": confidence,
            },
        )
        return {
            "status": "ok",
            "burnout_score": burnout_score,
            "trend": burnout_trend,
            "confidence": burnout_confidence,
            "contributors": burnout_contributors,
            "disease_risks": disease_risks,
            "correlations": correlations,
            "insights": list(state.ai_insights or []),
            "recommendations": list(state.ai_recommendations or []),
        }

    def get_output(self, state: HealthState) -> OutputJSON:
        """
        Canonical OutputJSON for /output endpoint and frontend Tab 2.
        Assembles: ranked_risks (burnout + disease) + insights + actions.
        """
        risks_data = self.get_risks(state)
        insights_data = self.get_insights(state)

        if risks_data.get("status") == "not_ready":
            return OutputJSON(
                status="not_ready",
                ranked_risks=[],
                insights=["Log at least a few days of sleep and activity to generate insights."],
                actions=["Submit your first sleep and activity logs above."],
                burnout_score=0.0,
                burnout_trend="stable",
                confidence=0.0,
            )

        ranked: list[RankedRisk] = []
        priority = 1

        # Burnout is always first candidate if non-zero
        burnout_score = float(risks_data.get("burnout_score", 0.0))
        burnout_trend = risks_data.get("trend", "stable")
        burnout_conf = float(risks_data.get("confidence", 0.0))
        burnout_contributors = list(risks_data.get("contributors", []))
        if burnout_score > 0.0:
            ranked.append(RankedRisk(
                name="Burnout",
                score=round(burnout_score, 3),
                priority=priority,
                trend=burnout_trend,
                confidence=round(burnout_conf, 3),
                drivers=burnout_contributors,
            ))
            priority += 1

        # Disease risks — sort by risk_score descending
        disease_risks: dict[str, Any] = risks_data.get("disease_risks", {})
        _pretty = {
            "metabolic": "Metabolic Risk",
            "diabetes": "Diabetes Risk",
            "cardiovascular": "Cardiovascular Risk",
            "mental_load": "Mental Load / Stress",
        }
        sorted_diseases = sorted(
            disease_risks.items(),
            key=lambda kv: kv[1].get("risk_score", 0.0),
            reverse=True,
        )
        for key, data in sorted_diseases:
            score = float(data.get("risk_score", 0.0))
            if score > 0.0:
                ranked.append(RankedRisk(
                    name=_pretty.get(key, key.replace("_", " ").title()),
                    score=round(score, 3),
                    priority=priority,
                    trend=data.get("trend", "stable"),
                    confidence=round(float(data.get("confidence", 0.0)), 3),
                    drivers=list(data.get("drivers", [])),
                ))
                priority += 1

        # Insights & actions from ActionService
        raw_insights: list[str] = []
        raw_actions: list[str] = []
        if insights_data.get("status") == "ok":
            raw_insights = list(insights_data.get("insights", []))[:5]
            raw_actions = list(insights_data.get("recommendations", []))[:3]

        # Fallback: AI insights/recs from state
        if not raw_insights:
            raw_insights = list(state.ai_insights or [])[:5]
        if not raw_actions:
            raw_actions = list(state.ai_recommendations or [])[:3]

        overall_confidence = float(risks_data.get("confidence", insights_data.get("confidence", 0.0)))

        logger.info(
            "OutputJSON assembled",
            extra={
                "user_id": state.user_id,
                "ranked_count": len(ranked),
                "burnout_score": burnout_score,
            },
        )

        return OutputJSON(
            ranked_risks=ranked,
            insights=raw_insights,
            actions=raw_actions,
            burnout_score=round(burnout_score, 3),
            burnout_trend=burnout_trend,
            confidence=round(overall_confidence, 3),
            status="ok",
        )


# ---------------------------------------------------------------------------
# Burnout: persistence × trend × recovery model
# ---------------------------------------------------------------------------

def _compute_burnout(
    state: HealthState,
) -> tuple[float, float, list[str], str]:
    """
    Returns (burnout_score, confidence, contributors, trend).

    Model (APP.md §7):
        base_score = sum of threshold violations
        persistence_factor = 1 + min(max_consecutive_neg_days / 14, 1.0)
        trend_factor = {decreasing: 0.85, increasing: 1.20, volatile: 1.10, else: 1.0}
        recovery_discount = signal if recovery_phase active
        final = clamp(base * persistence * trend - recovery, 0.0, 1.0)
        AI blend if ai burnout in risk_scores (deterministic 60%, AI 40%)
    """
    sleep = _sleep(state)
    activity = _activity(state)
    dev = state.deviation_metrics or {}

    avg_sleep = sleep.get("rolling_avg_7d")
    avg_activity = activity.get("rolling_avg_7d")
    sleep_dev = dev.get("sleep_deviation", 0.0)
    act_dev = dev.get("activity_deviation", 0.0)
    sleep_consec = dev.get("sleep_consecutive_negative_days", 0)
    act_consec = dev.get("activity_consecutive_negative_days", 0)
    sleep_trend = dev.get("sleep_trend", "stable")
    act_trend = dev.get("activity_trend", "stable")
    sleep_event = dev.get("sleep_event", "normal")
    act_event = dev.get("activity_event", "normal")

    contributors: list[str] = []
    base_score = 0.0

    if avg_sleep is not None and avg_sleep < _SLEEP_LOW:
        base_score += 0.25
        contributors.append("low_sleep")
    if sleep_dev < _SLEEP_DEV_WARN:
        base_score += 0.15
        contributors.append("sleep_drift")
    if avg_activity is not None and avg_activity < _ACTIVITY_LOW:
        base_score += 0.15
        contributors.append("low_activity")
    if act_dev < _ACTIVITY_DEV_WARN:
        base_score += 0.10
        contributors.append("activity_drift")

    if base_score == 0.0:
        return 0.0, _compute_confidence(state), [], "stable"

    # Persistence factor — more consecutive bad days = higher burnout
    max_consec = max(sleep_consec, act_consec)
    persistence_factor = 1.0 + min(max_consec / _BURNOUT_PERSISTENCE_CAP, 1.0)

    # Trend factor — worsening = higher weight, recovering = lower
    worst_trend = _worse_trend(sleep_trend, act_trend)
    trend_factors = {"increasing": 1.20, "volatile": 1.10, "decreasing": 0.85, "stable": 1.0}
    trend_factor = trend_factors.get(worst_trend, 1.0)

    # Recovery discount
    recovery_discount = 0.0
    if sleep_event == "recovery_phase":
        recovery_discount += 0.10
        if "sleep_drift" in contributors:
            contributors.remove("sleep_drift")
    if act_event == "recovery_phase":
        recovery_discount += 0.05

    raw_score = base_score * persistence_factor * trend_factor - recovery_discount

    # Blend with AI risk_scores if available (AI validated upstream)
    ai_burnout = (state.risk_scores or {}).get("burnout")
    if ai_burnout is not None:
        raw_score = 0.60 * raw_score + 0.40 * float(ai_burnout)

    burnout_score = round(min(max(raw_score, 0.0), 1.0), 4)
    confidence = _compute_confidence(state)

    # Output trend = worst of sleep/activity trends
    output_trend = worst_trend if worst_trend != "insufficient_data" else "stable"

    return burnout_score, confidence, contributors, output_trend


# ---------------------------------------------------------------------------
# Disease risk engine (rule-based, deterministic)
# ---------------------------------------------------------------------------

def _compute_disease_risks(state: HealthState, confidence: float) -> dict[str, Any]:
    """
    Rule-based disease risk scoring. Each disease:
        risk_score: float 0–1
        confidence: float 0–1
        drivers: list[str]
        trend: str
    """
    sleep = _sleep(state)
    activity = _activity(state)
    dev = state.deviation_metrics or {}
    labs = (state.biomarkers or {}).get("labs", [])

    avg_sleep = sleep.get("rolling_avg_7d", 0.0) or 0.0
    avg_activity = activity.get("rolling_avg_7d", 0.0) or 0.0
    sleep_consec = dev.get("sleep_consecutive_negative_days", 0)
    act_consec = dev.get("activity_consecutive_negative_days", 0)
    sleep_trend = dev.get("sleep_trend", "stable")
    act_trend = dev.get("activity_trend", "stable")
    burnout_score = (state.risk_scores or {}).get("burnout", 0.0)

    risks: dict[str, Any] = {}

    # — Metabolic risk —
    metabolic_score = 0.0
    metabolic_drivers: list[str] = []
    if avg_sleep > 0 and avg_sleep < _SLEEP_LOW:
        metabolic_score += 0.20
        metabolic_drivers.append("chronic_sleep_deficit")
    if avg_activity > 0 and avg_activity < _ACTIVITY_LOW:
        metabolic_score += 0.20
        metabolic_drivers.append("low_physical_activity")
    if sleep_consec >= 3 and avg_activity < _ACTIVITY_LOW:
        metabolic_score += 0.15
        metabolic_drivers.append("compounding_deficit_cluster")
    if metabolic_score > 0:
        risks["metabolic"] = {
            "risk_score": round(min(metabolic_score, 1.0), 4),
            "confidence": round(confidence * 0.85, 4),
            "drivers": metabolic_drivers,
            "trend": _worse_trend(sleep_trend, act_trend),
        }

    # — Diabetes risk —
    diabetes_score = 0.0
    diabetes_drivers: list[str] = []
    glucose_flag = any(
        "glucose" in str(lab.get("value_text", "")).lower() or
        "sugar" in str(lab.get("value_text", "")).lower()
        for lab in labs
    )
    if glucose_flag:
        diabetes_score += 0.40
        diabetes_drivers.append("glucose_lab_reported")
    if avg_activity > 0 and avg_activity < 4000:
        diabetes_score += 0.15
        diabetes_drivers.append("sedentary_lifestyle")
    if avg_sleep > 0 and avg_sleep < 5.5:
        diabetes_score += 0.10
        diabetes_drivers.append("severe_sleep_deficit")
    if diabetes_score > 0:
        # Reduce confidence if no lab data present
        diab_conf = round(confidence * (1.0 if glucose_flag else 0.55), 4)
        risks["diabetes"] = {
            "risk_score": round(min(diabetes_score, 1.0), 4),
            "confidence": diab_conf,
            "drivers": diabetes_drivers,
            "trend": act_trend,
        }

    # — Cardiovascular risk —
    cardio_score = 0.0
    cardio_drivers: list[str] = []
    if avg_activity > 0 and avg_activity < _ACTIVITY_VERY_LOW:
        cardio_score += 0.25
        cardio_drivers.append("very_low_activity")
    if sleep_consec >= 5:
        cardio_score += 0.15
        cardio_drivers.append("chronic_sleep_deficit")
    if float(burnout_score) > 0.60:
        cardio_score += 0.10
        cardio_drivers.append("high_burnout_load")
    if act_consec >= 5 and avg_activity < _ACTIVITY_LOW:
        cardio_score += 0.10
        cardio_drivers.append("prolonged_inactivity")
    if cardio_score > 0:
        risks["cardiovascular"] = {
            "risk_score": round(min(cardio_score, 1.0), 4),
            "confidence": round(confidence * 0.75, 4),
            "drivers": cardio_drivers,
            "trend": act_trend,
        }

    # — Mental load / stress risk —
    mental_score = 0.0
    mental_drivers: list[str] = []
    sleep_dev = dev.get("sleep_deviation", 0.0)
    if sleep_dev < -1.5:
        mental_score += 0.20
        mental_drivers.append("persistent_sleep_deficit")
    mood = (state.mental_state or {}).get("mood", {})
    mood_text = str(mood.get("last_value_text", "")).lower()
    negative_keywords = ["stressed", "anxious", "depressed", "exhausted", "overwhelmed", "burned"]
    if any(kw in mood_text for kw in negative_keywords):
        mental_score += 0.25
        mental_drivers.append("negative_mood_reported")
    if float(burnout_score) > 0.5:
        mental_score += 0.15
        mental_drivers.append("elevated_burnout")
    if mental_score > 0:
        risks["mental_load"] = {
            "risk_score": round(min(mental_score, 1.0), 4),
            "confidence": round(confidence * 0.80, 4),
            "drivers": mental_drivers,
            "trend": sleep_trend,
        }

    return risks


# ---------------------------------------------------------------------------
# Confidence scoring
# ---------------------------------------------------------------------------

def _compute_confidence(state: HealthState) -> float:
    """
    Confidence based on:
    - Data density: entries logged in last 7 days
    - Signal consistency: lower stddev = more reliable
    - Baseline readiness: has enough history for deviation comparison
    """
    sleep = _sleep(state)
    activity = _activity(state)

    sleep_count = sleep.get("rolling_count_7d", 0)
    act_count = activity.get("rolling_count_7d", 0)
    sleep_std = sleep.get("consistency_stddev_7d", 1.0)
    sleep_avg = sleep.get("rolling_avg_7d") or 7.0
    baseline_ready = sleep.get("baseline_ready", False)

    # Data density: ideal = 7 entries each
    data_density = min((sleep_count + act_count) / 14.0, 1.0)

    # Signal consistency: lower CV = higher confidence
    cv = sleep_std / sleep_avg if sleep_avg > 0 else 1.0
    consistency_score = max(0.0, 1.0 - min(cv, 1.0))

    # Baseline factor — confidence is higher once we have enough history
    baseline_factor = 1.0 if baseline_ready else 0.70

    confidence = data_density * 0.50 + consistency_score * 0.30 + 0.20 * baseline_factor
    return round(min(max(confidence, 0.0), 1.0), 3)


# ---------------------------------------------------------------------------
# Ranking and recommendation helpers
# ---------------------------------------------------------------------------

def _rank_issues(issues: list[dict]) -> list[str]:
    """
    Rank by: severity × 0.40 + persistence × 0.35 + impact × 0.25
    Return top 3 message strings (exclude recovery/positive signals).
    """
    actionable = [i for i in issues if i.get("severity", 0) > 0]
    scored = sorted(
        actionable,
        key=lambda x: x["severity"] * 0.40 + x["persistence"] * 0.35 + x["impact"] * 0.25,
        reverse=True,
    )
    return [item["message"] for item in scored[:3]]


def _top_recommendations(issues: list[dict]) -> list[str]:
    """Ranked, causal recommendations only. Max 3."""
    actionable = [i for i in issues if i.get("severity", 0) > 0 and "message" in i]
    scored = sorted(
        actionable,
        key=lambda x: x["severity"] * 0.40 + x["persistence"] * 0.35 + x["impact"] * 0.25,
        reverse=True,
    )
    # Convert to recommendation phrasing: prepend "Action: " for top items
    recs = []
    for item in scored[:3]:
        msg = item["message"]
        # Extract action part if causal format is present
        if ". " in msg:
            parts = msg.split(". ")
            recs.append(parts[-1])  # Last sentence is typically the action
        else:
            recs.append(msg)
    return recs


def _causal_message(root: str, duration: int, deviation: float, action: str) -> str:
    """
    Builds a causal message: ROOT + CONTEXT + ACTION.
    Example: "Sleep 4.8h average (below 6h). 5 consecutive days, −1.2h below baseline. Prioritise sleep."
    """
    parts = [root]
    if duration > 0:
        parts.append(f"{duration} consecutive days")
    if deviation < 0:
        parts.append(f"{abs(deviation):.1f}h below personal baseline")
    parts.append(action)
    return ". ".join(parts)


# ---------------------------------------------------------------------------
# Utility
# ---------------------------------------------------------------------------

def _sleep(state: HealthState) -> dict[str, Any]:
    return (state.habits or {}).get("sleep", {})


def _activity(state: HealthState) -> dict[str, Any]:
    return (state.habits or {}).get("activity", {})


def _worse_trend(*trends: str) -> str:
    """Return the 'worst' trend from a set of trend labels."""
    priority = {"increasing": 3, "volatile": 2, "stable": 1, "decreasing": 0, "insufficient_data": -1}
    # 'increasing' for deviation = getting worse, so highest priority
    best = max(trends, key=lambda t: priority.get(t, -1))
    return best
