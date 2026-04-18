from datetime import datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.ai.fl_agent import FLAgent
from app.ai.nai_agent import NAIAgent
from app.ai.thai_agent import THAIAgent
from app.core.database import Base
from app.schemas.ai_schema import FLContext, NAIResult, THAIOutput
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


def test_ai_flow_updates_state(db_session):
    ingestion = IngestionService()
    payload = IngestLogRequest(
        user_id="user-ai",
        timestamp=datetime.utcnow(),
        type="sleep",
        value_numeric=4.0,
        unit="hours",
        source="user",
        confidence=0.9,
    )
    ingestion.ingest_log(db_session, payload)

    fl = FLAgent()
    nai = NAIAgent()
    thai = THAIAgent()
    state_service = HealthStateService()
    state = state_service.get_or_create(db_session, "user-ai")

    fl_output = fl.extract("I sleep 4 hours and feel exhausted")
    fl_context = FLContext.model_validate(fl_output)
    nai_output = nai.analyze(
        health_state=state_service.to_response(state).model_dump(),
        recent_signals=[],
        context=fl_context.model_dump(),
    )
    nai_result = NAIResult.model_validate(nai_output)
    thai_output = thai.answer(
        state=state_service.to_response(state).model_dump(),
        insights=nai_result.insights,
        question="I sleep 4 hours and feel exhausted",
    )
    thai_validated = THAIOutput.model_validate(thai_output)

    updated_state = state_service.apply_ai_updates(
        db_session,
        state,
        nai_result=nai_result.model_dump(),
        memory_summary=thai_validated.memory_summary.model_dump(),
    )
    assert "burnout" in (updated_state.risk_scores or {})


def test_malformed_ai_output_rejected(db_session):
    state_service = HealthStateService()
    state = state_service.get_or_create(db_session, "user-ai-bad")
    with pytest.raises(Exception):
        state_service.apply_ai_updates(
            db_session,
            state,
            nai_result={"unexpected": "field"},
            memory_summary={"bad": "data"},
        )


def test_thai_fallback_response():
    thai = THAIAgent()
    output = thai.answer(state={}, insights=[], question="Hello")
    validated = THAIOutput.model_validate(output)
    assert validated.response