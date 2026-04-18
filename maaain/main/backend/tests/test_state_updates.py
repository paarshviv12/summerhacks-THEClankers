from datetime import datetime, timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.database import Base
from app.schemas.health_schema import IngestLogRequest
from app.services.ingestion_service import IngestionService
from app.services.state_service import HealthStateService


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_sleep_rolling_avg_updates(db_session):
    settings.rolling_window_days = 7
    ingestion = IngestionService()

    for day in range(5):
        payload = IngestLogRequest(
            user_id="user-1",
            timestamp=datetime.utcnow() - timedelta(days=day),
            type="sleep",
            value_numeric=5.0,
            unit="hours",
            source="user",
            confidence=0.9,
        )
        ingestion.ingest_log(db_session, payload)

    state_service = HealthStateService()
    state = state_service.get_or_create(db_session, "user-1")
    sleep_metrics = state.habits.get("sleep", {})
    assert sleep_metrics.get("rolling_avg_7d") == pytest.approx(5.0)


def test_rolling_avg_changes_over_time(db_session):
    settings.rolling_window_days = 7
    ingestion = IngestionService()

    payload_1 = IngestLogRequest(
        user_id="user-2",
        timestamp=datetime.utcnow() - timedelta(days=1),
        type="sleep",
        value_numeric=7.0,
        unit="hours",
        source="user",
        confidence=0.9,
    )
    payload_2 = IngestLogRequest(
        user_id="user-2",
        timestamp=datetime.utcnow(),
        type="sleep",
        value_numeric=5.0,
        unit="hours",
        source="user",
        confidence=0.9,
    )

    ingestion.ingest_log(db_session, payload_1)
    ingestion.ingest_log(db_session, payload_2)

    state_service = HealthStateService()
    state = state_service.get_or_create(db_session, "user-2")
    sleep_metrics = state.habits.get("sleep", {})
    assert sleep_metrics.get("rolling_avg_7d") == pytest.approx(6.0)


def test_invalid_input_rejected(db_session):
    with pytest.raises(ValueError):
        IngestLogRequest(
            user_id="user-3",
            timestamp=datetime.utcnow(),
            type="sleep",
            value_numeric=5.0,
            value_text="five",
            unit="hours",
            source="user",
            confidence=0.9,
        )
