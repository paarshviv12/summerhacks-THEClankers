"""
Tests for the YouFirst intelligence layer:
- Burnout persistence model
- Recovery detection
- Cross-signal correlation detection
- Disease risk scoring
"""
from datetime import datetime, timedelta
from unittest.mock import MagicMock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.database import Base
from app.models.health_state import HealthState
from app.schemas.health_schema import IngestLogRequest
from app.services.action_service import ActionService, _compute_burnout, _compute_confidence
from app.services.correlation_engine import CorrelationEngine
from app.services.ingestion_service import IngestionService
from app.services.state_service import (
    HealthStateService,
    _compute_series_trend,
    _count_consecutive_below_baseline,
    _detect_event_type,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = Session()
    try:
        yield session
    finally:
        session.close()


def _make_state(**kwargs) -> HealthState:
    """Build a HealthState mock with sensible defaults."""
    defaults = {
        "user_id": "test-user",
        "state_version": 1,
        "habits": {},
        "biomarkers": {},
        "mental_state": {},
        "risk_scores": {},
        "conditions": {},
        "deviation_metrics": {},
        "ai_insights": [],
        "ai_recommendations": [],
        "ai_correlations": [],
        "memory_summary": {},
        "last_updated": datetime.utcnow(),
    }
    defaults.update(kwargs)
    state = MagicMock(spec=HealthState)
    for k, v in defaults.items():
        setattr(state, k, v)
    return state


def _ingest_sleep(db, user_id: str, hours: float, days_ago: int = 0) -> None:
    ingestion = IngestionService()
    payload = IngestLogRequest(
        user_id=user_id,
        timestamp=datetime.utcnow() - timedelta(days=days_ago),
        type="sleep",
        value_numeric=hours,
        unit="hours",
        source="user",
        confidence=0.9,
    )
    ingestion.ingest_log(db, payload)


def _ingest_activity(db, user_id: str, steps: float, days_ago: int = 0) -> None:
    ingestion = IngestionService()
    payload = IngestLogRequest(
        user_id=user_id,
        timestamp=datetime.utcnow() - timedelta(days=days_ago),
        type="activity",
        value_numeric=steps,
        unit="steps",
        source="user",
        confidence=0.9,
    )
    ingestion.ingest_log(db, payload)


# ===========================================================================
# 1. Time-series intelligence helpers
# ===========================================================================

class TestSeriesTrend:
    def test_stable(self):
        assert _compute_series_trend([7.0, 7.1, 6.9, 7.0, 7.2]) == "stable"

    def test_decreasing(self):
        assert _compute_series_trend([7.0, 6.5, 6.0, 5.5, 5.0]) == "decreasing"

    def test_increasing(self):
        assert _compute_series_trend([5.0, 5.5, 6.0, 6.5, 7.0]) == "increasing"

    def test_volatile(self):
        # High variance relative to mean
        assert _compute_series_trend([3.0, 9.0, 3.5, 8.5, 2.0]) == "volatile"

    def test_insufficient_data(self):
        assert _compute_series_trend([7.0]) == "insufficient_data"
        assert _compute_series_trend([]) == "insufficient_data"


class TestConsecutiveBelowBaseline:
    def test_all_above(self):
        history = [{"value": 7.5}, {"value": 8.0}, {"value": 7.2}]
        assert _count_consecutive_below_baseline(history, 7.0) == 0

    def test_all_below(self):
        history = [{"value": 5.0}, {"value": 5.5}, {"value": 4.8}]
        assert _count_consecutive_below_baseline(history, 7.0) == 3

    def test_partial_from_end(self):
        history = [{"value": 7.5}, {"value": 5.0}, {"value": 5.5}]
        # Latest two are below 7.0
        assert _count_consecutive_below_baseline(history, 7.0) == 2

    def test_empty_history(self):
        assert _count_consecutive_below_baseline([], 7.0) == 0


class TestEventDetection:
    def test_crash_period(self):
        history = [{"value": v} for v in [7.0, 4.5, 4.5, 4.5, 4.5]]
        event = _detect_event_type(-2.0, 4, history)
        assert event == "crash_period"

    def test_baseline_shift(self):
        event = _detect_event_type(-1.5, 7, [])
        assert event == "baseline_shift"

    def test_recovery_phase(self):
        history = [{"value": v} for v in [4.5, 5.0, 5.5, 6.0, 6.5]]
        event = _detect_event_type(-0.3, 0, history)
        assert event == "recovery_phase"

    def test_normal(self):
        history = [{"value": 7.0}, {"value": 7.0}, {"value": 7.0}]
        event = _detect_event_type(-0.1, 0, history)
        assert event == "normal"


# ===========================================================================
# 2. Burnout persistence model
# ===========================================================================

class TestBurnoutPersistence:
    def test_no_data_returns_zero(self):
        state = _make_state()
        score, _, _, _ = _compute_burnout(state)
        assert score == 0.0

    def test_mild_sleep_deficit_low_score(self):
        state = _make_state(
            habits={"sleep": {"rolling_avg_7d": 5.8, "rolling_count_7d": 3}},
            deviation_metrics={
                "sleep_deviation": -0.5,
                "sleep_consecutive_negative_days": 1,
                "sleep_trend": "stable",
                "sleep_event": "normal",
                "activity_deviation": 0.0,
                "activity_consecutive_negative_days": 0,
                "activity_trend": "stable",
                "activity_event": "normal",
            },
        )
        score, _, contributors, _ = _compute_burnout(state)
        assert score > 0.0
        assert "low_sleep" in contributors

    def test_persistence_raises_score(self):
        """More consecutive negative days → higher burnout score."""
        base_state = _make_state(
            habits={
                "sleep": {"rolling_avg_7d": 5.0, "rolling_count_7d": 7},
                "activity": {"rolling_avg_7d": 3000.0, "rolling_count_7d": 7},
            },
            deviation_metrics={
                "sleep_deviation": -1.5,
                "sleep_consecutive_negative_days": 1,
                "sleep_trend": "stable",
                "sleep_event": "normal",
                "activity_deviation": -1500.0,
                "activity_consecutive_negative_days": 1,
                "activity_trend": "stable",
                "activity_event": "normal",
            },
        )
        persisted_state = _make_state(
            habits={
                "sleep": {"rolling_avg_7d": 5.0, "rolling_count_7d": 7},
                "activity": {"rolling_avg_7d": 3000.0, "rolling_count_7d": 7},
            },
            deviation_metrics={
                "sleep_deviation": -1.5,
                "sleep_consecutive_negative_days": 10,  # much longer streak
                "sleep_trend": "decreasing",
                "sleep_event": "crash_period",
                "activity_deviation": -1500.0,
                "activity_consecutive_negative_days": 8,
                "activity_trend": "decreasing",
                "activity_event": "normal",
            },
        )
        score_base, _, _, _ = _compute_burnout(base_state)
        score_persisted, _, _, _ = _compute_burnout(persisted_state)
        assert score_persisted > score_base, "Persistent deficit must yield higher burnout score"

    def test_recovery_reduces_score(self):
        """Recovery event on sleep should reduce burnout vs same base metrics."""
        state_no_recovery = _make_state(
            habits={
                "sleep": {"rolling_avg_7d": 5.5, "rolling_count_7d": 5},
                "activity": {"rolling_avg_7d": 4000.0, "rolling_count_7d": 5},
            },
            deviation_metrics={
                "sleep_deviation": -1.2,
                "sleep_consecutive_negative_days": 4,
                "sleep_trend": "stable",
                "sleep_event": "normal",
                "activity_deviation": -800.0,
                "activity_consecutive_negative_days": 3,
                "activity_trend": "stable",
                "activity_event": "normal",
            },
        )
        state_recovery = _make_state(
            habits={
                "sleep": {"rolling_avg_7d": 5.5, "rolling_count_7d": 5},
                "activity": {"rolling_avg_7d": 4000.0, "rolling_count_7d": 5},
            },
            deviation_metrics={
                "sleep_deviation": -1.2,
                "sleep_consecutive_negative_days": 4,
                "sleep_trend": "increasing",  # improving
                "sleep_event": "recovery_phase",  # recovery active
                "activity_deviation": -800.0,
                "activity_consecutive_negative_days": 3,
                "activity_trend": "stable",
                "activity_event": "recovery_phase",
            },
        )
        score_no_recovery, _, _, _ = _compute_burnout(state_no_recovery)
        score_recovery, _, _, _ = _compute_burnout(state_recovery)
        assert score_recovery < score_no_recovery, "Recovery phase must reduce burnout score"

    def test_increasing_trend_raises_score(self):
        """Worsening sleep trend should increase burnout vs stable."""
        base_metrics = {
            "sleep_deviation": -1.2,
            "sleep_consecutive_negative_days": 3,
            "sleep_event": "normal",
            "activity_deviation": -800.0,
            "activity_consecutive_negative_days": 2,
            "activity_event": "normal",
        }
        state_stable = _make_state(
            habits={"sleep": {"rolling_avg_7d": 5.5, "rolling_count_7d": 5},
                    "activity": {"rolling_avg_7d": 4000.0, "rolling_count_7d": 5}},
            deviation_metrics={**base_metrics, "sleep_trend": "stable", "activity_trend": "stable"},
        )
        state_worsening = _make_state(
            habits={"sleep": {"rolling_avg_7d": 5.5, "rolling_count_7d": 5},
                    "activity": {"rolling_avg_7d": 4000.0, "rolling_count_7d": 5}},
            deviation_metrics={**base_metrics, "sleep_trend": "increasing", "activity_trend": "decreasing"},
        )
        score_stable, _, _, _ = _compute_burnout(state_stable)
        score_worsening, _, _, _ = _compute_burnout(state_worsening)
        assert score_worsening > score_stable

    def test_burnout_score_clamped_to_one(self):
        extreme_state = _make_state(
            habits={
                "sleep": {"rolling_avg_7d": 3.0, "rolling_count_7d": 7},
                "activity": {"rolling_avg_7d": 500.0, "rolling_count_7d": 7},
            },
            deviation_metrics={
                "sleep_deviation": -4.0,
                "sleep_consecutive_negative_days": 14,
                "sleep_trend": "increasing",
                "sleep_event": "crash_period",
                "activity_deviation": -5000.0,
                "activity_consecutive_negative_days": 14,
                "activity_trend": "increasing",
                "activity_event": "crash_period",
            },
        )
        score, _, _, _ = _compute_burnout(extreme_state)
        assert score <= 1.0


# ===========================================================================
# 3. Correlation detection
# ===========================================================================

class TestCorrelationEngine:
    def test_fatigue_cluster_detected(self):
        state = _make_state(
            habits={
                "sleep": {"rolling_avg_7d": 5.0, "rolling_count_7d": 7, "consistency_stddev_7d": 0.3},
                "activity": {"rolling_avg_7d": 3000.0, "rolling_count_7d": 7},
            },
            deviation_metrics={
                "sleep_deviation": -1.5,
                "sleep_consecutive_negative_days": 4,
                "sleep_trend": "stable",
                "sleep_event": "crash_period",
                "activity_deviation": -2000.0,
                "activity_consecutive_negative_days": 4,
                "activity_trend": "stable",
                "activity_event": "normal",
            },
        )
        engine = CorrelationEngine()
        patterns = engine.detect_patterns(state)
        assert any("fatigue" in p.lower() for p in patterns), "Expected fatigue cluster pattern"

    def test_burnout_progression_detected(self):
        state = _make_state(
            habits={
                "sleep": {"rolling_avg_7d": 5.5, "rolling_count_7d": 7, "consistency_stddev_7d": 0.3},
                "activity": {"rolling_avg_7d": 4000.0, "rolling_count_7d": 7},
            },
            deviation_metrics={
                "sleep_deviation": -1.5,
                "sleep_consecutive_negative_days": 5,
                "sleep_trend": "decreasing",
                "sleep_event": "crash_period",
                "activity_deviation": -1500.0,
                "activity_consecutive_negative_days": 3,
                "activity_trend": "stable",
                "activity_event": "normal",
            },
        )
        engine = CorrelationEngine()
        patterns = engine.detect_patterns(state)
        assert any("burnout" in p.lower() for p in patterns), "Expected burnout progression pattern"

    def test_recovery_detected(self):
        state = _make_state(
            habits={
                "sleep": {"rolling_avg_7d": 6.8, "rolling_count_7d": 5, "consistency_stddev_7d": 0.2},
                "activity": {"rolling_avg_7d": 6000.0, "rolling_count_7d": 5},
            },
            deviation_metrics={
                "sleep_deviation": 0.2,
                "sleep_consecutive_negative_days": 0,
                "sleep_trend": "increasing",
                "sleep_event": "recovery_phase",
                "activity_deviation": 500.0,
                "activity_consecutive_negative_days": 0,
                "activity_trend": "increasing",
                "activity_event": "recovery_phase",
            },
        )
        engine = CorrelationEngine()
        patterns = engine.detect_patterns(state)
        assert any("recover" in p.lower() for p in patterns), "Expected recovery pattern"

    def test_no_patterns_healthy_state(self):
        state = _make_state(
            habits={
                "sleep": {"rolling_avg_7d": 7.5, "rolling_count_7d": 7, "consistency_stddev_7d": 0.3},
                "activity": {"rolling_avg_7d": 8000.0, "rolling_count_7d": 7},
            },
            deviation_metrics={
                "sleep_deviation": 0.5,
                "sleep_consecutive_negative_days": 0,
                "sleep_trend": "stable",
                "sleep_event": "normal",
                "activity_deviation": 500.0,
                "activity_consecutive_negative_days": 0,
                "activity_trend": "stable",
                "activity_event": "normal",
            },
        )
        engine = CorrelationEngine()
        patterns = engine.detect_patterns(state)
        assert len(patterns) == 0, "Healthy state should produce no warning patterns"


# ===========================================================================
# 4. Disease risk scoring
# ===========================================================================

class TestDiseaseRiskEngine:
    def test_metabolic_risk_from_low_sleep_and_activity(self):
        state = _make_state(
            habits={
                "sleep": {"rolling_avg_7d": 5.0, "rolling_count_7d": 7, "consistency_stddev_7d": 0.5},
                "activity": {"rolling_avg_7d": 3000.0, "rolling_count_7d": 7},
            },
            deviation_metrics={
                "sleep_deviation": -1.5,
                "sleep_consecutive_negative_days": 5,
                "sleep_trend": "stable",
                "sleep_event": "normal",
                "activity_deviation": -2000.0,
                "activity_consecutive_negative_days": 5,
                "activity_trend": "stable",
                "activity_event": "normal",
            },
        )
        action = ActionService()
        result = action.get_risks(state)
        assert result["status"] == "ok"
        assert "metabolic" in result["disease_risks"], "Metabolic risk should be detected"
        assert result["disease_risks"]["metabolic"]["risk_score"] > 0.3

    def test_diabetes_risk_from_glucose_lab(self):
        state = _make_state(
            habits={
                "sleep": {"rolling_avg_7d": 5.0, "rolling_count_7d": 5, "consistency_stddev_7d": 0.5},
                "activity": {"rolling_avg_7d": 3500.0, "rolling_count_7d": 5},
            },
            biomarkers={"labs": [{"value_text": "glucose elevated", "value_numeric": None, "unit": "mg/dL", "timestamp": datetime.utcnow().isoformat()}]},
            deviation_metrics={
                "sleep_deviation": -1.0,
                "sleep_consecutive_negative_days": 3,
                "sleep_trend": "stable",
                "sleep_event": "normal",
                "activity_deviation": -1000.0,
                "activity_consecutive_negative_days": 3,
                "activity_trend": "stable",
                "activity_event": "normal",
            },
        )
        action = ActionService()
        result = action.get_risks(state)
        assert "diabetes" in result["disease_risks"], "Diabetes risk should be flagged from glucose lab"
        assert result["disease_risks"]["diabetes"]["risk_score"] >= 0.40

    def test_no_disease_risk_healthy_state(self):
        state = _make_state(
            habits={
                "sleep": {"rolling_avg_7d": 7.5, "rolling_count_7d": 7, "consistency_stddev_7d": 0.3},
                "activity": {"rolling_avg_7d": 8000.0, "rolling_count_7d": 7},
            },
            deviation_metrics={
                "sleep_deviation": 0.5,
                "sleep_consecutive_negative_days": 0,
                "sleep_trend": "stable",
                "sleep_event": "normal",
                "activity_deviation": 500.0,
                "activity_consecutive_negative_days": 0,
                "activity_trend": "stable",
                "activity_event": "normal",
            },
        )
        action = ActionService()
        result = action.get_risks(state)
        assert result["status"] == "ok"
        assert len(result["disease_risks"]) == 0, "Healthy state should have no disease risks"

    def test_cardiovascular_risk_very_low_activity(self):
        state = _make_state(
            habits={
                "sleep": {"rolling_avg_7d": 6.0, "rolling_count_7d": 7, "consistency_stddev_7d": 0.3},
                "activity": {"rolling_avg_7d": 1500.0, "rolling_count_7d": 7},
            },
            deviation_metrics={
                "sleep_deviation": 0.0,
                "sleep_consecutive_negative_days": 0,
                "sleep_trend": "stable",
                "sleep_event": "normal",
                "activity_deviation": -2000.0,
                "activity_consecutive_negative_days": 6,
                "activity_trend": "stable",
                "activity_event": "normal",
            },
        )
        action = ActionService()
        result = action.get_risks(state)
        assert "cardiovascular" in result["disease_risks"]
        assert result["disease_risks"]["cardiovascular"]["risk_score"] >= 0.25


# ===========================================================================
# 5. Confidence scoring
# ===========================================================================

class TestConfidenceScoring:
    def test_zero_data_low_confidence(self):
        state = _make_state()
        conf = _compute_confidence(state)
        assert conf < 0.4, "No data should yield low confidence"

    def test_full_data_high_confidence(self):
        state = _make_state(
            habits={
                "sleep": {
                    "rolling_avg_7d": 7.0,
                    "rolling_count_7d": 7,
                    "consistency_stddev_7d": 0.2,
                    "baseline_ready": True,
                },
                "activity": {"rolling_avg_7d": 7000.0, "rolling_count_7d": 7},
            }
        )
        conf = _compute_confidence(state)
        assert conf > 0.6, "Full data should yield high confidence"

    def test_partial_data_medium_confidence(self):
        state = _make_state(
            habits={
                "sleep": {
                    "rolling_avg_7d": 7.0,
                    "rolling_count_7d": 3,
                    "consistency_stddev_7d": 0.5,
                    "baseline_ready": False,
                },
                "activity": {"rolling_avg_7d": 5000.0, "rolling_count_7d": 2},
            }
        )
        conf = _compute_confidence(state)
        assert 0.1 < conf < 0.8


# ===========================================================================
# 6. Full pipeline integration test
# ===========================================================================

class TestFullPipelineIntelligence:
    def test_sleep_deficit_generates_ranked_insights(self, db_session):
        settings.rolling_window_days = 7
        user_id = "user-intel-1"
        # Log 5 days of poor sleep
        for day in range(5):
            _ingest_sleep(db_session, user_id, hours=4.5, days_ago=day)

        state_svc = HealthStateService()
        state = state_svc.get_or_create(db_session, user_id)

        action = ActionService()
        insights = action.get_insights(state)
        risks = action.get_risks(state)

        assert insights["status"] == "ok"
        assert len(insights["insights"]) > 0, "Should have at least one insight"
        assert risks["burnout_score"] > 0.0, "Burnout should be non-zero"
        assert risks["confidence"] > 0.0

    def test_output_format_matches_spec(self, db_session):
        """Verify /risks output has all required fields from the spec."""
        user_id = "user-intel-2"
        _ingest_sleep(db_session, user_id, hours=5.0)
        _ingest_activity(db_session, user_id, steps=3000)

        state_svc = HealthStateService()
        state = state_svc.get_or_create(db_session, user_id)

        action = ActionService()
        risks = action.get_risks(state)

        # Required fields per spec §10
        assert "burnout_score" in risks
        assert "trend" in risks
        assert "confidence" in risks
        assert "contributors" in risks
        assert "disease_risks" in risks
        assert isinstance(risks["burnout_score"], float)
        assert 0.0 <= risks["burnout_score"] <= 1.0
        assert 0.0 <= risks["confidence"] <= 1.0
