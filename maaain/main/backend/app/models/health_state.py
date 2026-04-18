from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String
from sqlalchemy.types import JSON

from app.core.database import Base


def _json_col(**kw):
    """Use JSONB on PostgreSQL, JSON on everything else (e.g. SQLite for tests)."""
    try:
        from sqlalchemy.dialects.postgresql import JSONB
        return Column(JSONB, **kw)
    except Exception:
        return Column(JSON, **kw)


class HealthState(Base):
    __tablename__ = "health_state"

    user_id = Column(String, primary_key=True, index=True)
    state_version = Column(Integer, default=1, nullable=False)
    biomarkers = Column(JSON, default=dict)
    habits = Column(JSON, default=dict)
    mental_state = Column(JSON, default=dict)
    risk_scores = Column(JSON, default=dict)
    conditions = Column(JSON, default=dict)
    deviation_metrics = Column(JSON, default=dict)
    ai_insights = Column(JSON, default=list)
    ai_recommendations = Column(JSON, default=list)
    ai_correlations = Column(JSON, default=list)
    memory_summary = Column(JSON, default=dict)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
